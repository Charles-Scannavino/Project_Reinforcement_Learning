"""PER tests without official evaluation data."""

import numpy as np
import pytest
import torch

from src.agents.per import PrioritizedDoubleDQNAgent, PrioritizedReplayBuffer


def filled(alpha=0.6):
    buffer = PrioritizedReplayBuffer(3, 2, 42, alpha=alpha)
    for i in range(3):
        state = np.full(2, i, dtype=np.float32)
        buffer.add(state, i, 0.1, state, False)
    return buffer


def test_priority_tree_and_probabilities():
    buffer = filled(alpha=1)
    buffer.update_priorities([0, 1, 2], [1, 2, 7])
    np.testing.assert_allclose(buffer.sums[1], 10 + 3e-6)
    *_, indices, weights = buffer.sample(20000, beta=1)
    np.testing.assert_allclose(
        np.bincount(indices, minlength=3) / len(indices),
        [0.1, 0.2, 0.7],
        atol=0.015,
    )
    expected = (1 + 1e-6) / (np.array([1, 2, 7])[indices] + 1e-6)
    np.testing.assert_allclose(weights, expected, rtol=1e-6)


def test_zero_alpha_uniform_weights():
    buffer = filled(alpha=0)
    buffer.update_priorities([0, 1, 2], [0, 2, 200])
    *_, indices, weights = buffer.sample(12000, beta=0.8)
    np.testing.assert_allclose(
        np.bincount(indices, minlength=3) / len(indices),
        [1 / 3] * 3,
        atol=0.02,
    )
    np.testing.assert_array_equal(weights, np.ones(len(indices)))


def test_repeated_indices_and_overwrite():
    buffer = filled(alpha=1)
    buffer.update_priorities([0, 0, 1], [-8, 2, 4])
    assert buffer.sums[buffer.leaf] == pytest.approx(8 + 1e-6)
    buffer.update_priorities([0], [0])
    state = np.ones(2, dtype=np.float32)
    buffer.add(state, 2, 0, state, True)
    assert len(buffer) == 3
    assert buffer.sums[buffer.leaf] == pytest.approx(8 + 1e-6)
    assert buffer.mins[1] == pytest.approx(1)
    assert buffer.cursor == 1


def test_partial_buffer_and_determinism():
    a = PrioritizedReplayBuffer(7, 2, 42)
    b = PrioritizedReplayBuffer(7, 2, 42)
    state = np.zeros(2, dtype=np.float32)
    for buffer in (a, b):
        for i in range(2):
            buffer.add(state, i, 0, state, False)
    sa, sb = a.sample(100, 0.4), b.sample(100, 0.4)
    for x, y in zip(sa, sb, strict=True):
        np.testing.assert_array_equal(x, y)
    assert sa[-2].max() < 2


@pytest.mark.parametrize("errors", [[np.nan], [np.inf]])
def test_nonfinite_priority(errors):
    with pytest.raises(ValueError, match="Invalid priority update"):
        filled().update_priorities([0], errors)


def test_per_training_and_beta():
    torch.set_num_threads(1)
    agent = PrioritizedDoubleDQNAgent(
        hidden_size=16,
        batch_size=4,
        buffer_size=10,
        target_update_freq=2,
        per_updates=3,
    )
    assert agent.beta_at(0) == pytest.approx(0.4)
    assert agent.beta_at(1) == pytest.approx(0.7)
    assert agent.beta_at(2) == pytest.approx(1)
    assert agent.train_step() is None
    state = np.ones(7, dtype=np.float32)
    for _ in range(8):
        agent.buffer.add(state, 3, 1, state, True)
    assert np.isfinite(agent.train_step())
    assert np.isfinite(agent.train_step())
    assert agent.updates == 2
    for key, value in agent.q_network.state_dict().items():
        torch.testing.assert_close(value, agent.target_network.state_dict()[key])
    assert agent.buffer.max_priority >= 1

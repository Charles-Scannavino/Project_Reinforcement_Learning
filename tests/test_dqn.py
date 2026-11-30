"""Unit tests for the DQN baseline."""

import numpy as np
import pytest
import torch

from src.agents.dqn import DQNAgent, QNetwork, ReplayBuffer
from src.trading_env import make_env


def test_network_shape():
    network = QNetwork()
    states = torch.zeros((64, 7))
    values = network(states)

    assert values.shape == (64, 5)
    assert torch.isfinite(values).all()


def test_replay_buffer():
    buffer = ReplayBuffer(capacity=10, state_size=7, seed=42)

    state = np.zeros(7, dtype=np.float32)

    for i in range(15):
        buffer.add(state, i % 5, 0.01, state, False)

    assert len(buffer) == 10

    states, actions, rewards, next_states, dones = buffer.sample(4)

    assert states.shape == (4, 7)
    assert next_states.shape == (4, 7)
    assert actions.shape == (4,)
    assert rewards.shape == (4,)
    assert dones.shape == (4,)


def test_dqn_training_step():
    agent = DQNAgent(
        hidden_size=16,
        batch_size=4,
        target_update_freq=2,
        device="cpu",
    )

    state = np.ones(7, dtype=np.float32)

    assert agent.train_step() is None

    for _ in range(8):
        agent.buffer.add(state, 3, 1.0, state, True)

    initial_target = {
        key: value.clone() for key, value in agent.target_network.state_dict().items()
    }

    loss = agent.train_step()

    assert np.isfinite(loss)
    assert agent.updates == 1

    for key, value in agent.target_network.state_dict().items():
        assert torch.equal(value, initial_target[key])

    loss = agent.train_step()

    assert np.isfinite(loss)
    assert agent.updates == 2

    online = agent.q_network.state_dict()
    target = agent.target_network.state_dict()

    for key in online:
        torch.testing.assert_close(online[key], target[key])


def test_evaluation_action():
    agent = DQNAgent(device="cpu")
    state = np.zeros(7, dtype=np.float32)

    action = agent.choose_action_eval(state)

    assert 0 <= action < 5
    assert action == agent.choose_action_eval(state)
    assert agent.updates == 0
    assert len(agent.buffer) == 0


def test_official_evaluation_is_not_accessible():
    with pytest.raises(ValueError, match="Unsupported dataset"):
        make_env("evaluation")

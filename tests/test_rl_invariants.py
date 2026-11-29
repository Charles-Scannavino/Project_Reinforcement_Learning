"""Analytical RL invariant tests for Bellman targets, PER math, and E2E determinism."""

from __future__ import annotations

import json
from copy import deepcopy
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import torch
from torch import nn

from src import train, validation
from src.agents.dqn import DoubleDQNAgent, DQNAgent
from src.agents.per import PrioritizedDoubleDQNAgent
from src.trading_env import _make_env


def _install_deterministic_linear_heads(
    agent: DQNAgent,
    lr: float = 0.01,
) -> tuple[nn.Linear, nn.Linear]:
    """Replace Q/target networks with linear layers whose argmax actions diverge.

    Using distinct online and target weights ensures DQN and Double DQN yield
    strictly different bootstrapped targets whenever ``done=False``.
    """
    online = nn.Linear(3, 4)
    target = nn.Linear(3, 4)

    with torch.no_grad():
        online.weight.copy_(
            torch.tensor(
                [
                    [0.2, -0.1, 0.4],
                    [1.5, 0.8, 0.3],
                    [-0.4, 0.2, 0.1],
                    [0.1, 0.5, -0.3],
                ],
                dtype=torch.float32,
            )
        )
        online.bias.copy_(torch.tensor([0.1, 2.0, -0.2, 0.3], dtype=torch.float32))

        target.weight.copy_(
            torch.tensor(
                [
                    [2.0, 0.9, 0.5],
                    [0.1, -0.2, 0.2],
                    [0.3, 0.4, -0.5],
                    [-0.6, 0.2, 0.7],
                ],
                dtype=torch.float32,
            )
        )
        target.bias.copy_(torch.tensor([4.0, 0.5, -0.1, 0.2], dtype=torch.float32))

    target.eval()
    target.requires_grad_(False)

    agent.q_network = online
    agent.target_network = target
    agent.optimizer = torch.optim.Adam(agent.q_network.parameters(), lr=lr)
    return deepcopy(online).eval(), deepcopy(target).eval()


def _sample_transitions(
    dones: tuple[bool, bool, bool, bool],
) -> list[tuple[np.ndarray, int, float, np.ndarray, bool]]:
    """Return four distinct transitions spanning all actions and mixed rewards."""
    return [
        (
            np.array([1.0, 0.5, -0.5], dtype=np.float32),
            0,
            1.25,
            np.array([0.8, 0.4, 0.2], dtype=np.float32),
            dones[0],
        ),
        (
            np.array([-0.3, 1.2, 0.7], dtype=np.float32),
            1,
            -0.50,
            np.array([0.5, 0.9, 0.1], dtype=np.float32),
            dones[1],
        ),
        (
            np.array([0.4, -0.8, 1.1], dtype=np.float32),
            2,
            0.75,
            np.array([1.1, 0.3, 0.6], dtype=np.float32),
            dones[2],
        ),
        (
            np.array([0.9, 0.2, -0.4], dtype=np.float32),
            3,
            2.00,
            np.array([0.6, 0.7, 0.4], dtype=np.float32),
            dones[3],
        ),
    ]


def _manual_bellman_targets(
    agent_cls: type[DQNAgent],
    pre_online: nn.Module,
    pre_target: nn.Module,
    rewards: torch.Tensor,
    next_states: torch.Tensor,
    dones: torch.Tensor,
    gamma: float,
) -> torch.Tensor:
    """Compute exact analytical Bellman targets for DQN or Double DQN."""
    with torch.no_grad():
        if agent_cls is DQNAgent:
            next_q = pre_target(next_states).max(dim=1).values
        else:
            best_actions = pre_online(next_states).argmax(dim=1, keepdim=True)
            next_q = pre_target(next_states).gather(1, best_actions).squeeze(1)
        return rewards + gamma * (1.0 - dones) * next_q


@pytest.mark.parametrize("agent_cls", [DQNAgent, DoubleDQNAgent])
@pytest.mark.parametrize(
    "dones",
    [
        (False, False, False, False),
        (True, True, True, True),
        (False, True, False, True),
    ],
)
def test_analytical_bellman_target_and_mse_loss(
    agent_cls: type[DQNAgent],
    dones: tuple[bool, bool, bool, bool],
) -> None:
    """Verify exact Bellman MSE loss for ``done=False``, ``done=True``, and mixed."""
    gamma = 0.9
    agent = agent_cls(
        state_size=3,
        n_actions=4,
        hidden_size=8,
        lr=0.01,
        gamma=gamma,
        batch_size=4,
        buffer_size=4,
        target_update_freq=10,
        seed=42,
        device="cpu",
    )
    pre_online, pre_target = _install_deterministic_linear_heads(agent, lr=0.01)

    transitions = _sample_transitions(dones)
    for transition in transitions:
        agent.buffer.add(*transition)

    states_t = torch.tensor(np.stack([t[0] for t in transitions]), dtype=torch.float32)
    actions_t = torch.tensor([t[1] for t in transitions], dtype=torch.int64)
    rewards_t = torch.tensor([t[2] for t in transitions], dtype=torch.float32)
    next_states_t = torch.tensor(
        np.stack([t[3] for t in transitions]), dtype=torch.float32
    )
    dones_t = torch.tensor([float(t[4]) for t in transitions], dtype=torch.float32)

    with torch.no_grad():
        current_q = pre_online(states_t).gather(1, actions_t.unsqueeze(1)).squeeze(1)
        targets = _manual_bellman_targets(
            agent_cls,
            pre_online,
            pre_target,
            rewards_t,
            next_states_t,
            dones_t,
            gamma,
        )
        expected_loss = float(((current_q - targets) ** 2).mean().item())

    actual_loss = agent.train_step()

    assert actual_loss is not None
    assert actual_loss == pytest.approx(expected_loss, rel=1e-6, abs=1e-7)
    assert agent.updates == 1

    # Online weights must update while target weights stay frozen before sync.
    assert not torch.equal(agent.q_network.weight, pre_online.weight)
    assert torch.equal(agent.target_network.weight, pre_target.weight)
    assert torch.equal(agent.target_network.bias, pre_target.bias)


def test_dqn_and_double_dqn_diverge_only_when_bootstrapping() -> None:
    """Confirm ``gamma`` bootstrapping separates DQN and Double DQN on non-terminals."""
    losses: dict[tuple[str, bool], float] = {}

    for done in (False, True):
        for name, agent_cls in (("dqn", DQNAgent), ("ddqn", DoubleDQNAgent)):
            agent = agent_cls(
                state_size=3,
                n_actions=4,
                hidden_size=8,
                lr=0.01,
                gamma=0.95,
                batch_size=4,
                buffer_size=4,
                target_update_freq=10,
                seed=42,
                device="cpu",
            )
            _install_deterministic_linear_heads(agent, lr=0.01)
            for transition in _sample_transitions((done, done, done, done)):
                agent.buffer.add(*transition)
            loss = agent.train_step()
            assert loss is not None
            losses[(name, done)] = loss

    # Terminal batches share exact target y = r, while non-terminal batches diverge.
    assert losses[("dqn", True)] == pytest.approx(losses[("ddqn", True)], rel=1e-6)
    assert losses[("dqn", False)] != pytest.approx(losses[("ddqn", False)], rel=1e-3)


def test_analytical_per_weighted_loss_and_sumtree_priority_updates(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Verify IS-weighted PER loss and SumTree leaf updates with ``done=False``."""
    gamma = 0.9
    alpha = 0.7
    n_items = 8
    agent = PrioritizedDoubleDQNAgent(
        state_size=3,
        n_actions=4,
        hidden_size=8,
        lr=0.01,
        gamma=gamma,
        batch_size=8,
        buffer_size=n_items,
        target_update_freq=10,
        seed=42,
        device="cpu",
        per_alpha=alpha,
        per_beta_start=0.5,
        per_beta_end=1.0,
        per_updates=5,
    )
    pre_online, pre_target = _install_deterministic_linear_heads(agent, lr=0.01)

    base_transitions = _sample_transitions((False, False, False, False))
    for i in range(n_items):
        s, a, r, ns, done = base_transitions[i % 4]
        scale = 1.0 + 0.15 * i
        agent.buffer.add(s * scale, a, r + 0.2 * i, ns * scale, done)

    # Assign heterogeneous priorities so importance-sampling weights are non-trivial.
    agent.buffer.update_priorities(
        list(range(n_items)),
        [0.25, 0.5, 1.0, 2.0, 4.0, 6.0, 8.0, 12.0],
    )
    leaf_offset = agent.buffer.leaf
    masses_before = agent.buffer.sums[leaf_offset : leaf_offset + n_items].copy()

    captured_beta: list[float] = []
    captured_batch: list[tuple[np.ndarray, ...]] = []
    original_sample = agent.buffer.sample

    def spy_sample(batch_size: int, beta: float) -> tuple[np.ndarray, ...]:
        batch = original_sample(batch_size, beta)
        captured_beta.append(beta)
        captured_batch.append(batch)
        return batch

    monkeypatch.setattr(agent.buffer, "sample", spy_sample)

    actual_loss = agent.train_step()

    assert actual_loss is not None
    assert captured_beta == [pytest.approx(0.5)]

    states, actions, rewards, next_states, dones, indices, weights = captured_batch[0]
    assert np.all(dones == 0.0)
    assert float(weights.min()) < float(weights.max())

    states_t = torch.as_tensor(states, dtype=torch.float32)
    actions_t = torch.as_tensor(actions, dtype=torch.int64)
    rewards_t = torch.as_tensor(rewards, dtype=torch.float32)
    next_states_t = torch.as_tensor(next_states, dtype=torch.float32)
    dones_t = torch.as_tensor(dones, dtype=torch.float32)
    weights_t = torch.as_tensor(weights, dtype=torch.float32)

    with torch.no_grad():
        current_q = pre_online(states_t).gather(1, actions_t.unsqueeze(1)).squeeze(1)
        targets = _manual_bellman_targets(
            DoubleDQNAgent,
            pre_online,
            pre_target,
            rewards_t,
            next_states_t,
            dones_t,
            gamma,
        )
        td = targets - current_q
        expected_loss = float((weights_t * td.square()).mean().item())

    assert actual_loss == pytest.approx(expected_loss, rel=1e-6, abs=1e-7)

    # Verify SumTree leaf masses updated to (max(|td|) + eps) ** alpha per sampled leaf.
    td_np = td.cpu().numpy().astype(np.float64)
    eps = agent.buffer.epsilon
    expected_masses = masses_before.copy()
    for leaf_idx in np.unique(indices):
        leaf_max_td = float(np.max(np.abs(td_np[indices == leaf_idx])))
        expected_masses[leaf_idx] = (leaf_max_td + eps) ** alpha

    actual_masses = agent.buffer.sums[leaf_offset : leaf_offset + n_items]
    np.testing.assert_allclose(actual_masses, expected_masses, rtol=1e-6, atol=1e-9)
    np.testing.assert_allclose(
        agent.buffer.mins[leaf_offset : leaf_offset + n_items],
        expected_masses,
        rtol=1e-6,
        atol=1e-9,
    )
    assert agent.buffer.sums[1] == pytest.approx(float(expected_masses.sum()), rel=1e-6)
    assert agent.buffer.mins[1] == pytest.approx(float(expected_masses.min()), rel=1e-6)


@pytest.mark.parametrize(
    ("replay_mode", "expected_agent_name"),
    [
        ("uniform", "DDQN"),
        ("per", "DDQN"),
    ],
)
def test_train_main_end_to_end_determinism(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    make_synthetic_ohlcv,
    replay_mode: str,
    expected_agent_name: str,
) -> None:
    """Verify repeated ``train.main`` runs produce bit-for-bit identical artifacts."""
    train_df = make_synthetic_ohlcv(n_hours=50, start="2026-01-01", seed=101)
    val_df = make_synthetic_ohlcv(n_hours=36, start="2026-02-01", seed=202)

    def synthetic_make_env(
        split: str,
        feature_set: str = "base",
        window: str = "V4",
        positions: list[float] | None = None,
        **_kwargs: object,
    ):
        frame = train_df if split == "train" else val_df
        return _make_env(frame, positions=positions)

    monkeypatch.setattr(train, "ROOT", tmp_path)
    monkeypatch.setattr(train, "LEARNING_STARTS", 20)
    monkeypatch.setattr(train, "make_env", synthetic_make_env)
    monkeypatch.setattr(validation, "make_env", synthetic_make_env)

    base_argv = [
        "--algorithm",
        "ddqn",
        "--replay",
        replay_mode,
        "--steps",
        "120",
        "--seed",
        "42",
        "--hidden-size",
        "16",
        "--batch-size",
        "16",
        "--buffer-size",
        "128",
        "--train-freq",
        "4",
        "--target-update-freq",
        "10",
        "--epsilon-decay-steps",
        "50",
        "--lr",
        "0.001",
    ]

    run_a = f"e2e_{replay_mode}_a"
    run_b = f"e2e_{replay_mode}_b"
    train.main([*base_argv, "--run-id", run_a])
    train.main([*base_argv, "--run-id", run_b])

    res_a = tmp_path / "results" / run_a
    res_b = tmp_path / "results" / run_b
    model_a = tmp_path / "models" / run_a / "dqn.pt"
    model_b = tmp_path / "models" / run_b / "dqn.pt"

    assert model_a.is_file()
    assert model_b.is_file()

    weights_a = torch.load(model_a, map_location="cpu", weights_only=True)
    weights_b = torch.load(model_b, map_location="cpu", weights_only=True)
    assert list(weights_a.keys()) == list(weights_b.keys())
    for key in weights_a:
        assert torch.isfinite(weights_a[key]).all()
        assert torch.equal(weights_a[key], weights_b[key])

    for artifact in ("config.json", "training.csv", "validation.csv"):
        text_a = (res_a / artifact).read_text(encoding="utf-8")
        text_b = (res_b / artifact).read_text(encoding="utf-8")
        assert text_a == text_b

    config = json.loads((res_a / "config.json").read_text(encoding="utf-8"))
    assert config["steps"] == 120
    assert config["seed"] == 42

    training_df = pd.read_csv(res_a / "training.csv")
    assert len(training_df) >= 3  # 120 steps across 49-step episodes spans >=3 rows.
    assert int(training_df["global_step"].iloc[-1]) == 120
    assert int(training_df["updates"].iloc[-1]) == train.planned_updates(120, 4, 16)
    assert np.isfinite(training_df["mean_loss"].dropna().to_numpy()).all()

    val_results = pd.read_csv(res_a / "validation.csv")
    assert list(val_results["agent"]) == [
        expected_agent_name,
        "Random",
        "BuyAndHold",
        "Cash",
        "Short",
    ]
    assert (val_results["steps"] == len(val_df) - 1).all()
    assert np.isfinite(val_results["portfolio_return"].to_numpy()).all()

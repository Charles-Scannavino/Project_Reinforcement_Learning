"""Action-space configuration and compatibility tests."""

import json

import numpy as np
import pytest
import torch

from src import train
from src.agents.dqn import DoubleDQNAgent
from src.trading_env import POSITIONS, make_env, validate_positions
from src.validation import evaluate_validation

SETS = [
    [-1, 0, 0.5, 1, 2],
    [-1, 0, 1],
    [0, 0.5, 1],
    [-1, -0.5, 0, 0.5, 1],
    [-1, -0.5, 0, 0.25, 0.5, 0.75, 1],
]


@pytest.mark.parametrize("positions", SETS)
def test_positions_parser(positions):
    assert train.parse_positions(",".join(map(str, positions))) == positions
    assert validate_positions() == POSITIONS


@pytest.mark.parametrize(
    "value",
    [
        "",
        "0",
        "-1,1",
        "-1,0",
        "0,1,1",
        "1,0",
        "-2,0,1",
        "0,1,3",
        "0,1,nan",
        "0,1,inf",
        "a,0,1",
    ],
)
def test_invalid_positions(value):
    with pytest.raises(ValueError, match="Invalid positions"):
        train.parse_positions(value)


@pytest.mark.parametrize("positions", SETS[1:])
def test_final_positions_protection(positions):
    with pytest.raises(
        ValueError, match="Final training requires historical positions"
    ):
        train.main(
            [
                "--run-id",
                "invalid_final_positions",
                "--positions=" + ",".join(map(str, positions)),
            ],
            final_training=True,
        )


@pytest.mark.parametrize("positions", SETS)
def test_positions_config(monkeypatch, tmp_path, positions):
    class StopBeforeEnvironment(Exception):
        pass

    captured = {}

    def stop_environment(*args, **kwargs):
        captured.update(kwargs)
        raise StopBeforeEnvironment

    monkeypatch.setattr(train, "ROOT", tmp_path)
    monkeypatch.setattr(train, "make_env", stop_environment)
    with pytest.raises(StopBeforeEnvironment):
        train.main(
            [
                "--run-id",
                "positions_test",
                "--steps",
                "1200",
                "--positions=" + ",".join(map(str, positions)),
            ]
        )
    config = json.loads(
        (tmp_path / "results/positions_test/config.json").read_text(encoding="utf-8")
    )
    if positions == POSITIONS:
        assert "positions" not in config
        assert "positions" not in captured
    else:
        assert config["positions"] == captured["positions"] == positions


@pytest.mark.parametrize("positions", SETS)
def test_environment_and_cash_validation(positions):
    env = make_env("validation", positions=positions)
    try:
        state, _ = env.reset(seed=42)
        assert env.observation_space.shape == (7,)
        assert env.action_space.n == len(positions)
        assert np.isfinite(state).all()
        state, reward, _, _, _ = env.step(positions.index(0))
        assert np.isfinite(state).all()
        assert np.isfinite(reward)
    finally:
        env.close()

    class AlwaysCash:
        def choose_action_eval(self, state):
            return positions.index(0)

    result = evaluate_validation(AlwaysCash(), positions=positions)
    assert result["steps"] == 743
    assert result["action_changes"] == 0
    assert result[f"action_{positions.index(0)}_count"] == 743
    assert sum(result[f"action_{i}_count"] for i in range(len(positions))) == 743
    assert result["portfolio_return"] == pytest.approx(0)
    assert result["truncated"] and not result["terminated"]


@pytest.mark.parametrize("positions", SETS)
def test_network_dimensions_and_penalty(positions):
    n = len(positions)
    agent = DoubleDQNAgent(state_size=7, n_actions=n, hidden_size=128)
    assert agent.q_network(torch.zeros((2, 7))).shape == (2, n)
    assert sum(p.numel() for p in agent.q_network.parameters()) == 17536 + 129 * n
    penalty = train.position_change_penalty(
        positions.index(0), positions.index(1), 0.001, positions=positions
    )
    assert penalty == pytest.approx(0.001)

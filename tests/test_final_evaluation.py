"""Test the frozen final evaluator without measuring official performance."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import torch

from src import evaluate_final, trading_env
from src.evaluate_final import (
    CSV_COLUMNS,
    check_results,
    load_evaluation_data,
    load_final_agent,
    make_evaluation_env,
)
from src.teacher_evaluator import evaluate_agent
from tests.conftest import requires_data


def _assert_internal_evaluation_data() -> None:
    """Verify internal V4 validation slice loaded for smoke evaluation."""
    frame = load_evaluation_data(official=False)

    assert len(frame) == 744
    assert frame.index.min() == pd.Timestamp("2026-07-17", tz="UTC")
    assert frame.index.max() == pd.Timestamp("2026-08-16 23:00:00", tz="UTC")


def _assert_teacher_evaluator_smoke(
    frame: pd.DataFrame,
    tmp_path: Path,
    expected_steps: int,
) -> None:
    """Run ``evaluate_agent`` and verify schema, CSV output, and weight immutability."""
    env = make_evaluation_env(frame)
    agent = load_final_agent()
    weights_before = {
        key: value.clone() for key, value in agent.q_network.state_dict().items()
    }
    output = tmp_path / "test.csv"

    try:
        result = evaluate_agent(
            agent,
            env.unwrapped,
            num_episodes=2,
            max_steps=None,
            render=False,
            csv_path=output,
        )

        check_results(result, 2)
        assert list(result.columns) == CSV_COLUMNS
        assert (result["steps"] == expected_steps).all()
        assert output.is_file()

        for key, value in agent.q_network.state_dict().items():
            assert torch.equal(weights_before[key], value)
    finally:
        env.close()


def test_frozen_model() -> None:
    """Verify SHA-256 checked frozen final model loads in eval mode."""
    agent = load_final_agent()

    assert not agent.q_network.training
    assert sum(p.numel() for p in agent.q_network.parameters()) == 18181
    assert all(not p.requires_grad for p in agent.q_network.parameters())

    action = agent.choose_action_eval(np.zeros(7, dtype=np.float32))
    assert action in range(5)


@pytest.mark.data
@requires_data
def test_internal_evaluation_data() -> None:
    """Verify internal evaluation frame from local processed pickles."""
    _assert_internal_evaluation_data()


@pytest.mark.data
@requires_data
def test_teacher_evaluator(tmp_path: Path) -> None:
    """Smoke-test teacher evaluator on local internal validation data."""
    frame = load_evaluation_data(official=False)
    _assert_teacher_evaluator_smoke(frame, tmp_path, expected_steps=743)


def test_internal_evaluation_data_synthetic(
    monkeypatch: pytest.MonkeyPatch,
    synthetic_processed_dir: Path,
) -> None:
    """Hermetic offline verification of internal and official evaluation loaders."""
    monkeypatch.setattr(trading_env, "DATA", synthetic_processed_dir)
    monkeypatch.setattr(evaluate_final, "DATA", synthetic_processed_dir)
    _assert_internal_evaluation_data()

    official = load_evaluation_data(official=True)
    assert len(official) == 744
    assert official.index.min() == pd.Timestamp("2026-08-17", tz="UTC")
    assert official.index.max() == pd.Timestamp("2026-09-16 23:00:00", tz="UTC")


def test_teacher_evaluator_synthetic(make_synthetic_ohlcv, tmp_path: Path) -> None:
    """Hermetic offline smoke test of ``evaluate_agent`` with frozen weights."""
    frame = make_synthetic_ohlcv(n_hours=120, start="2026-07-17", seed=42)
    _assert_teacher_evaluator_smoke(frame, tmp_path, expected_steps=119)


def test_invalid_csv() -> None:
    """Verify ``check_results`` rejects malformed CSV schemas."""
    with pytest.raises(ValueError, match="Invalid CSV format"):
        check_results(
            pd.DataFrame({"wrong_column": [1]}),
            1,
        )

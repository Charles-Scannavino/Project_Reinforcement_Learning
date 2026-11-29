"""Verify the final training protocol without official evaluation."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from src import trading_env, train_final
from src.trading_env import (
    load_final_train_data,
    load_window_data,
    make_final_train_env,
)
from tests.conftest import requires_data


def _assert_final_training_data() -> None:
    """Verify full-year final training frame chronology and concatenation."""
    frame = load_final_train_data()

    assert len(frame) == 8760
    assert frame.index.is_unique
    assert frame.index.min() == pd.Timestamp("2025-08-17", tz="UTC")
    assert frame.index.max() == pd.Timestamp("2026-08-16 23:00:00", tz="UTC")

    expected = pd.concat(
        [
            load_window_data("train", window="V4"),
            load_window_data("validation", window="V4"),
        ]
    )
    pd.testing.assert_frame_equal(frame, expected)


def _assert_final_training_environment() -> None:
    """Verify final training environment reset and single-step contract."""
    env = make_final_train_env()
    try:
        state, _ = env.reset(seed=42)
        assert env.observation_space.shape == (7,)
        assert env.action_space.n == 5
        assert np.isfinite(state).all()

        state, reward, terminated, truncated, _ = env.step(1)
        assert np.isfinite(state).all()
        assert np.isfinite(reward)
        assert not terminated
        assert not truncated
    finally:
        env.close()


@pytest.mark.data
@requires_data
def test_final_training_data() -> None:
    """Verify final training data invariants on local processed pickles."""
    _assert_final_training_data()


@pytest.mark.data
@requires_data
def test_final_training_environment() -> None:
    """Verify final training environment initialization on local pickles."""
    _assert_final_training_environment()


def test_final_training_data_synthetic(
    monkeypatch: pytest.MonkeyPatch,
    synthetic_processed_dir: Path,
) -> None:
    """Hermetic offline verification of final training data loading."""
    monkeypatch.setattr(trading_env, "DATA", synthetic_processed_dir)
    _assert_final_training_data()


def test_final_training_environment_synthetic(
    monkeypatch: pytest.MonkeyPatch,
    synthetic_processed_dir: Path,
) -> None:
    """Hermetic offline verification of the final training environment."""
    monkeypatch.setattr(trading_env, "DATA", synthetic_processed_dir)
    _assert_final_training_environment()


@pytest.mark.parametrize(
    ("argv", "expected_steps", "expected_run_id"),
    [
        ([], "80000", "final"),
        (
            ["--smoke"],
            "1200",
            "final_smoke_seed42",
        ),
    ],
)
def test_final_configuration(
    monkeypatch: pytest.MonkeyPatch,
    argv: list[str],
    expected_steps: str,
    expected_run_id: str,
) -> None:
    """Verify ``train_final.main`` dispatches frozen E5d arguments."""
    captured: dict[str, object] = {}

    def fake_train(args: list[str], *, final_training: bool) -> None:
        captured["args"] = dict(zip(args[::2], args[1::2], strict=True))
        captured["final_training"] = final_training

    monkeypatch.setattr(train_final, "train_main", fake_train)
    train_final.main(argv)

    assert captured["final_training"] is True
    assert captured["args"] == {
        "--algorithm": "ddqn",
        "--feature-set": "base",
        "--lr": "0.0001",
        "--hidden-size": "128",
        "--epsilon-decay-steps": "40000",
        "--epsilon-min": "0.10",
        "--turnover-penalty": "0",
        "--device": "cpu",
        "--seed": "42",
        "--steps": expected_steps,
        "--run-id": expected_run_id,
    }

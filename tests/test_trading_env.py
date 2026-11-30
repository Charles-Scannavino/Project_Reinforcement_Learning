"""Unit tests for the real ``src.trading_env`` environment builders and helpers."""

from __future__ import annotations

import numpy as np
import pytest

from src.trading_env import (
    POSITIONS,
    WINDOWS,
    _make_env,
    prepare_env_data,
    window_dates,
)


def test_prepare_env_data_strips_timezone_without_mutating_input(
    make_synthetic_ohlcv,
) -> None:
    """Verify ``prepare_env_data`` localizes UTC timestamps on a defensive copy."""
    raw = make_synthetic_ohlcv(n_hours=32, start="2026-01-01", seed=7)
    assert raw.index.tz is not None
    assert raw["date_close"].dt.tz is not None

    prepared = prepare_env_data(raw)

    assert prepared is not raw
    assert prepared.index.tz is None
    assert prepared["date_close"].dt.tz is None
    # Input DataFrame must remain untouched with UTC timestamps intact.
    assert raw.index.tz is not None
    assert raw["date_close"].dt.tz is not None


@pytest.mark.parametrize("action", range(len(POSITIONS)))
def test_trading_environment_multi_step_rollout(
    make_synthetic_ohlcv,
    action: int,
) -> None:
    """Verify multi-step rollouts through ``src.trading_env._make_env``."""
    df = make_synthetic_ohlcv(n_hours=48, start="2026-01-01", seed=42)
    env = _make_env(df)

    try:
        state, info = env.reset(seed=42)
        assert state.shape == (7,)
        assert np.isfinite(state).all()
        assert env.action_space.n == len(POSITIONS)
        assert info["position"] == 0

        steps = 0
        terminated = False
        truncated = False
        while not (terminated or truncated):
            chosen = action if steps % 3 == 0 else POSITIONS.index(0)
            state, reward, terminated, truncated, info = env.step(chosen)
            assert state.shape == (7,)
            assert np.isfinite(state).all()
            assert np.isfinite(reward)
            assert info["portfolio_valuation"] > 0
            steps += 1

        assert steps == len(df) - 1
        assert truncated
        assert not terminated
    finally:
        env.close()


def test_trading_environment_momentum_state_dimension(make_synthetic_ohlcv) -> None:
    """Verify momentum-enriched frames expose 10-dimensional state vectors."""
    df = make_synthetic_ohlcv(
        n_hours=40,
        start="2026-01-01",
        seed=99,
        include_features=True,
        include_momentum=True,
    )
    env = _make_env(df)

    try:
        state, _ = env.reset(seed=42)
        assert state.shape == (10,)
        assert np.isfinite(state).all()

        next_state, reward, terminated, truncated, _ = env.step(POSITIONS.index(1))
        assert next_state.shape == (10,)
        assert np.isfinite(next_state).all()
        assert np.isfinite(reward)
        assert not terminated
        assert not truncated
    finally:
        env.close()


def test_window_dates_contract() -> None:
    """Verify chronological window bounds and rejection of unknown windows."""
    for window, (start, end) in WINDOWS.items():
        dates = window_dates(window)
        assert dates == {
            "train_start": "2025-08-17",
            "train_end_exclusive": start,
            "validation_start": start,
            "validation_end_exclusive": end,
        }

    with pytest.raises(ValueError, match="Unsupported window"):
        window_dates("V99")

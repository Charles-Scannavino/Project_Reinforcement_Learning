"""Test the official TradingEnv configuration."""

import gym_trading_env  # noqa: F401
import gymnasium as gym
import numpy as np
import pandas as pd
import pytest


@pytest.mark.parametrize("action", range(5))
def test_trading_environment(action):
    rng = np.random.default_rng(42)
    n = 250

    close = 100_000 * np.exp(np.cumsum(rng.normal(0, 0.001, n)))

    df = pd.DataFrame(
        {
            "open": close,
            "high": close * 1.001,
            "low": close * 0.999,
            "close": close,
            "volume": rng.uniform(10, 100, n),
        },
        index=pd.date_range(
            "2025-08-17",
            periods=n,
            freq="h",
        ),
    )

    df["feature_close"] = df["close"].pct_change()
    df["feature_open"] = df["open"] / df["close"]
    df["feature_high"] = df["high"] / df["close"]
    df["feature_low"] = df["low"] / df["close"]

    df["feature_volume"] = df["volume"] / df["volume"].rolling(168).max()

    df = df.dropna()

    env = gym.make(
        "TradingEnv",
        df=df,
        positions=[-1, 0, 0.5, 1, 2],
        trading_fees=0.0001,
        borrow_interest_rate=0.000003,
        verbose=0,
    )

    try:
        state, _info = env.reset(seed=42)

        assert state.shape == (7,)
        assert np.isfinite(state).all()
        assert env.action_space.n == 5

        state, reward, terminated, truncated, _info = env.step(action)

        assert state.shape == (7,)
        assert np.isfinite(state).all()
        assert np.isfinite(reward)
        assert not terminated
        assert not truncated

    finally:
        env.close()

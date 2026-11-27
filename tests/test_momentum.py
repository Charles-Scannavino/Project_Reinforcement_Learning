"""Tests for causal momentum features and dataset preservation."""

import numpy as np
import pandas as pd
import pytest

from src.agents.baselines import ShortAgent
from src.prepare_momentum import HORIZONS, PROCESSED, momentum_features
from src.trading_env import make_env


def test_momentum_is_causal():
    close = pd.Series(
        np.arange(1, 301, dtype=float),
        index=pd.date_range("2025-01-01", periods=300, freq="h"),
    )

    altered = close.copy()
    altered.iloc[200:] *= 10

    before = momentum_features(close)
    after = momentum_features(altered)

    pd.testing.assert_frame_equal(
        before.iloc[:200],
        after.iloc[:200],
    )

    for h in HORIZONS:
        expected = close.iloc[199] / close.iloc[199 - h] - 1

        assert before.iloc[199][f"feature_momentum_{h}h"] == pytest.approx(expected)


@pytest.mark.parametrize(
    "name, split, size",
    [
        ("train_inner", "train", 8016),
        ("validation", "validation", 744),
    ],
)
def test_enriched_dataset(name, split, size):
    original = pd.read_pickle(PROCESSED / f"{name}.pkl")

    enriched = pd.read_pickle(PROCESSED / f"{name}_momentum.pkl")

    assert len(enriched) == size
    assert enriched.index.equals(original.index)

    pd.testing.assert_frame_equal(
        enriched[original.columns],
        original,
    )

    assert len(enriched.columns) == len(original.columns) + 3

    assert np.isfinite(enriched.filter(like="feature").to_numpy()).all()

    for feature_set, state_size in [
        ("base", 7),
        ("momentum", 10),
    ]:
        env = make_env(split, feature_set=feature_set)

        try:
            state, _ = env.reset(seed=42)

            assert state.shape == (state_size,)
            assert env.action_space.n == 5

            next_state, reward, _, _, _ = env.step(1)

            assert np.isfinite(next_state).all()
            assert np.isfinite(reward)

        finally:
            env.close()


def test_short_agent():
    agent = ShortAgent()

    assert agent.choose_action_eval(np.zeros(10, dtype=np.float32)) == 0

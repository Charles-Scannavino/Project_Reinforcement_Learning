"""Tests for causal momentum features and enriched dataset preservation."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from src import trading_env
from src.agents.baselines import ShortAgent
from src.prepare_momentum import HORIZONS, PROCESSED, momentum_features
from src.trading_env import make_env
from tests.conftest import requires_momentum_data

MOMENTUM_SPLITS = [
    ("train_inner", "train", 8016),
    ("validation", "validation", 744),
]


def _assert_enriched_dataset(
    processed_dir: Path,
    name: str,
    split: str,
    size: int,
) -> None:
    """Verify enriched momentum pickle preserves base columns and env dims."""
    original = pd.read_pickle(processed_dir / f"{name}.pkl")
    enriched = pd.read_pickle(processed_dir / f"{name}_momentum.pkl")

    assert len(enriched) == size
    assert enriched.index.equals(original.index)
    pd.testing.assert_frame_equal(enriched[original.columns], original)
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


def test_momentum_is_causal() -> None:
    """Verify future price perturbations never alter past momentum features."""
    close = pd.Series(
        np.arange(1, 301, dtype=float),
        index=pd.date_range("2025-01-01", periods=300, freq="h"),
    )

    altered = close.copy()
    altered.iloc[200:] *= 10

    before = momentum_features(close)
    after = momentum_features(altered)

    pd.testing.assert_frame_equal(before.iloc[:200], after.iloc[:200])

    for horizon in HORIZONS:
        expected = close.iloc[199] / close.iloc[199 - horizon] - 1
        assert before.iloc[199][f"feature_momentum_{horizon}h"] == pytest.approx(
            expected
        )


@pytest.mark.data
@requires_momentum_data
@pytest.mark.parametrize(("name", "split", "size"), MOMENTUM_SPLITS)
def test_enriched_dataset(name: str, split: str, size: int) -> None:
    """Validate local enriched momentum pickles and environment dimensions."""
    _assert_enriched_dataset(PROCESSED, name, split, size)


@pytest.mark.parametrize(("name", "split", "size"), MOMENTUM_SPLITS)
def test_enriched_dataset_synthetic(
    monkeypatch: pytest.MonkeyPatch,
    synthetic_processed_dir: Path,
    name: str,
    split: str,
    size: int,
) -> None:
    """Hermetic offline verification of momentum dataset loading and env dims."""
    monkeypatch.setattr(trading_env, "DATA", synthetic_processed_dir)
    _assert_enriched_dataset(synthetic_processed_dir, name, split, size)


def test_short_agent() -> None:
    """Verify ``ShortAgent`` always selects the full-short action index."""
    agent = ShortAgent()
    assert agent.choose_action_eval(np.zeros(10, dtype=np.float32)) == 0

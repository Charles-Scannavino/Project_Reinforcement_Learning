"""Verify chronological robustness windows and split boundaries."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from src import trading_env
from src.trading_env import DATA, load_window_data
from tests.conftest import requires_data

WINDOW_SPECS = [
    ("V1", 5832, 720),
    ("V2", 6552, 744),
    ("V3", 7296, 720),
    ("V4", 8016, 744),
]


def _assert_window_integrity(
    data_dir: Path,
    window: str,
    train_count: int,
    validation_count: int,
) -> None:
    """Verify non-overlapping train/validation slicing for a chronological window."""
    train = load_window_data("train", window=window)
    validation = load_window_data("validation", window=window)

    assert len(train) == train_count
    assert len(validation) == validation_count
    assert train.index.is_unique
    assert validation.index.is_unique
    assert train.index.max() < validation.index.min()
    assert train.index.intersection(validation.index).empty
    assert train.index.min() == pd.Timestamp("2025-08-17", tz="UTC")
    assert validation.index.max() < pd.Timestamp("2026-08-17", tz="UTC")
    assert validation.index.min() - train.index.max() == pd.Timedelta(hours=1)

    full_train = pd.read_pickle(data_dir / "train.pkl")
    for frame in (train, validation):
        pd.testing.assert_frame_equal(frame, full_train.loc[frame.index])
        features = frame.filter(like="feature_")
        assert features.shape[1] == 5
        assert np.isfinite(features.to_numpy()).all()


@pytest.mark.data
@requires_data
@pytest.mark.parametrize(("window", "train_count", "validation_count"), WINDOW_SPECS)
def test_window_integrity(
    window: str,
    train_count: int,
    validation_count: int,
) -> None:
    """Verify V1-V4 chronological windows on local processed pickles."""
    _assert_window_integrity(DATA, window, train_count, validation_count)


@pytest.mark.parametrize(("window", "train_count", "validation_count"), WINDOW_SPECS)
def test_window_integrity_synthetic(
    monkeypatch: pytest.MonkeyPatch,
    synthetic_processed_dir: Path,
    window: str,
    train_count: int,
    validation_count: int,
) -> None:
    """Hermetic offline verification of V1-V4 chronological window slicing."""
    monkeypatch.setattr(trading_env, "DATA", synthetic_processed_dir)
    _assert_window_integrity(
        synthetic_processed_dir,
        window,
        train_count,
        validation_count,
    )


@pytest.mark.parametrize(
    ("split", "feature_set", "window", "match"),
    [
        ("evaluation", "base", "V4", "Unsupported dataset"),
        ("train", "base", "V5", "Unsupported window"),
        ("train", "momentum", "V1", "Additional windows support base features only"),
    ],
)
def test_invalid_windows(
    split: str,
    feature_set: str,
    window: str,
    match: str,
) -> None:
    """Verify unsupported split, window, and feature combinations raise ValueError."""
    with pytest.raises(ValueError, match=match):
        load_window_data(split, feature_set=feature_set, window=window)

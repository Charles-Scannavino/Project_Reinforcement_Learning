"""Verify chronological robustness windows."""

import numpy as np
import pandas as pd
import pytest

from src.trading_env import DATA, load_window_data


@pytest.mark.parametrize(
    "window, train_count, validation_count",
    [
        ("V1", 5832, 720),
        ("V2", 6552, 744),
        ("V3", 7296, 720),
        ("V4", 8016, 744),
    ],
)
def test_window_integrity(window, train_count, validation_count):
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

    full_train = pd.read_pickle(DATA / "train.pkl")

    for frame in (train, validation):
        pd.testing.assert_frame_equal(frame, full_train.loc[frame.index])

        features = frame.filter(like="feature_")

        assert features.shape[1] == 5
        assert np.isfinite(features.to_numpy()).all()


@pytest.mark.parametrize(
    "split, feature_set, window",
    [
        ("evaluation", "base", "V4"),
        ("train", "base", "V5"),
        ("train", "momentum", "V1"),
    ],
)
def test_invalid_windows(split, feature_set, window):
    with pytest.raises(ValueError):
        load_window_data(
            split,
            feature_set=feature_set,
            window=window,
        )

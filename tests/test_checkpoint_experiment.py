"""Data-independent checks of the E13i chronological protocol."""

import random

import numpy as np
import pandas as pd
import pytest
import torch

from src.run_checkpoint_experiment import SPECS, best_row, preserve_rng, split_frames


@pytest.fixture
def development():
    return pd.DataFrame(
        index=pd.date_range(
            "2025-08-17", "2026-08-17", freq="h", tz="UTC", inclusive="left"
        )
    )


@pytest.mark.parametrize("window", list(SPECS))
def test_chronological_split(development, window):
    development = development.rename_axis("date_open")

    training, selection, validation = split_frames(development, window)

    for frame in (training, selection, validation):
        assert frame.index.name == "date_open"

        expected = development.loc[
            (development.index >= frame.index[0])
            & (development.index <= frame.index[-1])
        ]

        pd.testing.assert_frame_equal(frame, expected)
    assert [len(training), len(selection), len(validation)] == list(SPECS[window][3:])
    assert training.index[-1] + pd.Timedelta(hours=1) == selection.index[0]
    assert selection.index[-1] + pd.Timedelta(hours=1) == validation.index[0]
    assert validation.index[-1] < pd.Timestamp("2026-08-17", tz="UTC")


def test_reject_invalid_development(development):
    with pytest.raises(ValueError, match="chronology"):
        split_frames(development.iloc[:-1], "V1")


def test_selection_earliest_tie():
    rows = [
        {"step": 20000, "exact_portfolio_return": 0.1},
        {"step": 10000, "exact_portfolio_return": 0.1},
        {"step": 30000, "exact_portfolio_return": -0.5},
    ]
    assert best_row(rows)["step"] == 10000


def test_selection_reject_nonfinite():
    with pytest.raises(ValueError, match="non-finite"):
        best_row([{"step": 10000, "exact_portfolio_return": float("nan")}])


def test_rng_restored_on_exception():
    with preserve_rng():
        expected = (random.random(), np.random.random(), torch.rand(1))

    def perturb_rng_and_raise():
        random.random()
        np.random.random()
        torch.rand(1)
        raise RuntimeError("test")

    with pytest.raises(RuntimeError, match="test"), preserve_rng():
        perturb_rng_and_raise()
    with preserve_rng():
        actual = (random.random(), np.random.random(), torch.rand(1))
    assert expected[:2] == actual[:2]
    assert torch.equal(expected[2], actual[2])

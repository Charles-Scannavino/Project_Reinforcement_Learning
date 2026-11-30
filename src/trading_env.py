"""Trading environments for training and internal validation."""

from pathlib import Path

import gym_trading_env  # noqa: F401
import gymnasium as gym
import numpy as np
import pandas as pd

from src.prepare_features import E12_FEATURE_SETS

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "processed"

POSITIONS = [-1, 0, 0.5, 1, 2]
TRADING_FEES = 0.0001
BORROW_INTEREST_RATE = 0.000003

DATASETS = {
    "train": "train_inner.pkl",
    "validation": "validation.pkl",
}


WINDOWS = {
    "V1": ("2026-04-17", "2026-05-17"),
    "V2": ("2026-05-17", "2026-06-17"),
    "V3": ("2026-06-17", "2026-07-17"),
    "V4": ("2026-07-17", "2026-08-17"),
}


def validate_positions(positions=None):
    """Return a finite, ordered set of target exposures including cash and long 1."""
    values = POSITIONS.copy() if positions is None else [float(p) for p in positions]
    if (
        len(values) < 2
        or not np.isfinite(values).all()
        or any(p < -1 or p > 2 for p in values)
        or values != sorted(set(values))
        or 0 not in values
        or 1 not in values
    ):
        raise ValueError("Invalid positions")
    return values


def window_dates(window):
    if window not in WINDOWS:
        raise ValueError(f"Unsupported window: {window}")

    start, end = WINDOWS[window]

    return {
        "train_start": "2025-08-17",
        "train_end_exclusive": start,
        "validation_start": start,
        "validation_end_exclusive": end,
    }


def prepare_env_data(frame):
    frame = frame.copy()

    frame.index = pd.to_datetime(frame.index, utc=True).tz_localize(None)

    if "date_close" in frame.columns:
        frame["date_close"] = pd.to_datetime(
            frame["date_close"], utc=True
        ).dt.tz_localize(None)

    return frame


def load_window_data(split, feature_set="base", window="V4"):
    if split not in DATASETS:
        raise ValueError(f"Unsupported dataset: {split}")

    if feature_set not in ("base", "momentum", *E12_FEATURE_SETS):
        raise ValueError(f"Unsupported feature set: {feature_set}")

    dates = window_dates(window)

    if window != "V4" and feature_set == "momentum":
        raise ValueError("Additional windows support base features only")

    if split == "train":
        start = dates["train_start"]
        end = dates["train_end_exclusive"]
    else:
        start = dates["validation_start"]
        end = dates["validation_end_exclusive"]

    expected = pd.date_range(
        start,
        end,
        freq="h",
        tz="UTC",
        inclusive="left",
    )

    filename = DATASETS[split] if window == "V4" else "train.pkl"

    if feature_set == "momentum":
        filename = filename.replace(".pkl", "_momentum.pkl")
    elif feature_set in E12_FEATURE_SETS:
        filename = f"train_{feature_set}.pkl"

    path = DATA / filename

    if not path.is_file():
        raise FileNotFoundError(path)

    frame = pd.read_pickle(path)

    if window != "V4" or feature_set in E12_FEATURE_SETS:
        frame = frame.loc[
            (frame.index >= expected[0]) & (frame.index <= expected[-1])
        ].copy()

    if not frame.index.equals(expected):
        raise ValueError(f"Invalid chronology: {window}/{split}")

    return frame


def load_final_train_data():
    frame = pd.read_pickle(DATA / "train.pkl")

    expected = pd.date_range(
        "2025-08-17",
        "2026-08-17",
        freq="h",
        tz="UTC",
        inclusive="left",
    )

    if not frame.index.equals(expected):
        raise ValueError("Invalid final training chronology")

    if len(frame) != 8760:
        raise ValueError("Invalid final training size")

    return frame


def make_final_train_env():
    return _make_env(load_final_train_data())


def make_env(split, feature_set="base", window="V4", positions=None):
    frame = load_window_data(split, feature_set=feature_set, window=window)
    return _make_env(frame, positions=positions)


def _make_env(frame, positions=None):
    return gym.make(
        "TradingEnv",
        name="BTCUSD",
        df=prepare_env_data(frame),
        positions=validate_positions(positions),
        trading_fees=TRADING_FEES,
        borrow_interest_rate=BORROW_INTEREST_RATE,
        initial_position=0,
        verbose=0,
    )

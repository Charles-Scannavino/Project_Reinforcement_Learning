"""Trading environments for training and internal validation."""

from pathlib import Path

import gym_trading_env  # noqa: F401
import gymnasium as gym
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "processed"

POSITIONS = [-1, 0, 0.5, 1, 2]
TRADING_FEES = 0.0001
BORROW_INTEREST_RATE = 0.000003

DATASETS = {
    "train": "train_inner.pkl",
    "validation": "validation.pkl",
}


def prepare_env_data(frame):
    frame = frame.copy()

    frame.index = pd.to_datetime(frame.index, utc=True).tz_localize(None)

    if "date_close" in frame.columns:
        frame["date_close"] = pd.to_datetime(
            frame["date_close"], utc=True
        ).dt.tz_localize(None)

    return frame


def make_env(split, feature_set="base"):
    if split not in DATASETS:
        raise ValueError(f"Unsupported dataset: {split}")

    if feature_set not in ("base", "momentum"):
        raise ValueError(f"Unsupported feature set: {feature_set}")

    filename = DATASETS[split]

    if feature_set == "momentum":
        filename = filename.replace(".pkl", "_momentum.pkl")

    path = DATA / filename

    if not path.is_file():
        raise FileNotFoundError(path)

    frame = pd.read_pickle(path)

    return gym.make(
        "TradingEnv",
        name="BTCUSD",
        df=prepare_env_data(frame),
        positions=POSITIONS.copy(),
        trading_fees=TRADING_FEES,
        borrow_interest_rate=BORROW_INTEREST_RATE,
        initial_position=0,
        verbose=0,
    )

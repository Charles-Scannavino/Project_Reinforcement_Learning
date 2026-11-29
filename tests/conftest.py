"""Shared pytest markers, data availability gates, and synthetic OHLCV fixtures."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from src.prepare_momentum import momentum_features

ROOT = Path(__file__).resolve().parents[1]
PROCESSED_DATA_DIR = ROOT / "data" / "processed"

REQUIRED_PROCESSED_FILES = (
    "train.pkl",
    "train_inner.pkl",
    "validation.pkl",
    "evaluation.pkl",
)
MOMENTUM_PROCESSED_FILES = (
    "train_inner_momentum.pkl",
    "validation_momentum.pkl",
)
BASE_FEATURE_COLUMNS = (
    "feature_close",
    "feature_open",
    "feature_high",
    "feature_low",
    "feature_volume",
)
ROLLING_VOLUME_HOURS = 7 * 24

HAS_PROCESSED_DATA = all(
    (PROCESSED_DATA_DIR / filename).is_file() for filename in REQUIRED_PROCESSED_FILES
)
HAS_MOMENTUM_DATA = HAS_PROCESSED_DATA and all(
    (PROCESSED_DATA_DIR / filename).is_file() for filename in MOMENTUM_PROCESSED_FILES
)

requires_data = pytest.mark.skipif(
    not HAS_PROCESSED_DATA,
    reason=(
        "Local data/processed/*.pkl not generated; "
        "run uv run python -m src.prepare_data"
    ),
)
requires_momentum_data = pytest.mark.skipif(
    not HAS_MOMENTUM_DATA,
    reason=(
        "Local momentum pickles not generated; "
        "run uv run python -m src.prepare_momentum"
    ),
)


def pytest_configure(config: pytest.Config) -> None:
    """Register the ``data`` marker so offline runs stay warning-free."""
    config.addinivalue_line(
        "markers",
        "data: tests requiring local data/processed/*.pkl files",
    )


def build_synthetic_ohlcv(
    n_hours: int = 240,
    start: str = "2026-01-01",
    seed: int = 42,
    *,
    include_features: bool = True,
    include_momentum: bool = False,
) -> pd.DataFrame:
    """Generate realistic, valid hourly Binance-like BTC/USDT candles.

    When causal features are requested, a 168-hour warm-up prefix is simulated
    and trimmed after rolling calculations so all returned rows are finite and
    free of look-ahead bias.
    """
    if n_hours < 1:
        raise ValueError("n_hours must be positive")

    warmup = ROLLING_VOLUME_HOURS if (include_features or include_momentum) else 0
    total_hours = n_hours + warmup

    start_ts = pd.Timestamp(start, tz="UTC")
    full_start = start_ts - pd.Timedelta(hours=warmup)
    index = pd.date_range(full_start, periods=total_hours, freq="h", tz="UTC")
    index.name = "date_open"

    rng = np.random.default_rng(seed)
    log_returns = rng.normal(0.0, 0.002, size=total_hours)
    close = 100_000.0 * np.exp(np.cumsum(log_returns))
    open_prices = np.empty_like(close)
    open_prices[0] = close[0] * (1.0 + rng.normal(0.0, 0.0005))
    open_prices[1:] = close[:-1]

    upper_wick = rng.uniform(0.0002, 0.004, size=total_hours)
    lower_wick = rng.uniform(0.0002, 0.004, size=total_hours)
    high = np.maximum(open_prices, close) * (1.0 + upper_wick)
    low = np.minimum(open_prices, close) * (1.0 - lower_wick)
    volume = rng.uniform(15.0, 250.0, size=total_hours)

    frame = pd.DataFrame(
        {
            "open": open_prices,
            "high": high,
            "low": low,
            "close": close,
            "volume": volume,
            "date_close": index + pd.Timedelta(hours=1) - pd.Timedelta(milliseconds=1),
        },
        index=index,
    )

    if include_features:
        frame["feature_close"] = frame["close"].pct_change()
        frame["feature_open"] = frame["open"] / frame["close"]
        frame["feature_high"] = frame["high"] / frame["close"]
        frame["feature_low"] = frame["low"] / frame["close"]
        frame["feature_volume"] = (
            frame["volume"] / frame["volume"].rolling(ROLLING_VOLUME_HOURS).max()
        )

    if include_momentum:
        frame = frame.join(momentum_features(frame["close"]))

    return frame.iloc[warmup:].copy()


def write_synthetic_processed_dataset(
    processed_dir: Path,
    *,
    seed: int = 42,
    include_momentum: bool = True,
) -> Path:
    """Write a complete synthetic mirror of ``data/processed/*.pkl`` offline."""
    processed_dir.mkdir(parents=True, exist_ok=True)

    train_start = pd.Timestamp("2025-08-17", tz="UTC")
    val_start = pd.Timestamp("2026-07-17", tz="UTC")
    eval_start = pd.Timestamp("2026-08-17", tz="UTC")
    eval_end = pd.Timestamp("2026-09-17", tz="UTC")
    total_hours = int((eval_end - train_start) / pd.Timedelta(hours=1))

    full = build_synthetic_ohlcv(
        n_hours=total_hours,
        start="2025-08-17",
        seed=seed,
        include_features=True,
        include_momentum=include_momentum,
    )
    base_cols = [col for col in full.columns if not col.startswith("feature_momentum_")]
    base = full[base_cols]

    train_full = base.loc[base.index < eval_start].copy()
    train_inner = base.loc[base.index < val_start].copy()
    validation = base.loc[(base.index >= val_start) & (base.index < eval_start)].copy()
    evaluation = base.loc[base.index >= eval_start].copy()

    train_full.to_pickle(processed_dir / "train.pkl")
    train_inner.to_pickle(processed_dir / "train_inner.pkl")
    validation.to_pickle(processed_dir / "validation.pkl")
    evaluation.to_pickle(processed_dir / "evaluation.pkl")

    if include_momentum:
        full.loc[train_inner.index].to_pickle(
            processed_dir / "train_inner_momentum.pkl"
        )
        full.loc[validation.index].to_pickle(processed_dir / "validation_momentum.pkl")

    return processed_dir


@pytest.fixture
def make_synthetic_ohlcv():
    """Return the reusable synthetic hourly BTC/USDT OHLCV DataFrame factory."""
    return build_synthetic_ohlcv


@pytest.fixture(scope="session")
def synthetic_processed_dir(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """Session-scoped read-only directory populated with synthetic processed pickles."""
    processed_dir = tmp_path_factory.mktemp("synthetic_data") / "processed"
    return write_synthetic_processed_dataset(
        processed_dir,
        seed=42,
        include_momentum=True,
    )

"""Create strictly causal multi-horizon momentum features for BTC/USDT splits."""

from __future__ import annotations

import argparse
import logging
from collections.abc import Sequence

import numpy as np
import pandas as pd

from src.rl_trading.config import (
    DATA,
    FINAL_TRAIN_END_EXCLUSIVE,
    PROCESSED,
    WINDOWS,
)
from src.rl_trading.config import ROOT as ROOT
from src.rl_trading.io import require

LOGGER = logging.getLogger(__name__)
HORIZONS: tuple[int, ...] = (6, 24, 168)
RAW_PATH = DATA / "binance-BTCUSDT-1h-20250810-20260917.pkl"


def momentum_features(close: pd.Series) -> pd.DataFrame:
    """Compute causal percentage-change momentum over 6h, 24h, and 168h horizons.

    Args:
        close: Chronologically indexed closing-price series.

    Returns:
        DataFrame aligned to ``close.index`` with columns
        ``feature_momentum_{6,24,168}h``.
    """
    return pd.DataFrame(
        {
            f"feature_momentum_{h}h": close.pct_change(periods=h, fill_method=None)
            for h in HORIZONS
        },
        index=close.index,
    )


def build_parser() -> argparse.ArgumentParser:
    """Build the CLI parser for causal momentum dataset enrichment."""
    return argparse.ArgumentParser(description=__doc__)


def main(argv: Sequence[str] | None = None) -> None:
    """Append causal 6h/24h/168h momentum features to V4 train and validation splits."""
    if not logging.getLogger().handlers:
        logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")

    build_parser().parse_args(argv)

    raw = pd.read_pickle(RAW_PATH)
    start = pd.Timestamp("2025-08-10", tz="UTC")
    end = pd.Timestamp(FINAL_TRAIN_END_EXCLUSIVE, tz="UTC")

    raw = raw.loc[(raw.index >= start) & (raw.index < end)].copy()
    expected = pd.date_range(start, end, freq="h", inclusive="left")
    require(raw.index.equals(expected), "Invalid momentum history")

    close = raw["close"]
    require(bool(np.isfinite(close.to_numpy()).all()), "Invalid close values")
    require(not bool((close <= 0).any()), "Non-positive prices")

    features = momentum_features(close)
    v4 = WINDOWS["V4"]

    for name, expected_size in [
        ("train_inner", v4.train_steps),
        ("validation", v4.validation_steps),
    ]:
        original = pd.read_pickle(PROCESSED / f"{name}.pkl")
        aligned_close = close.reindex(original.index)
        require(
            bool(np.allclose(original["close"].to_numpy(), aligned_close.to_numpy())),
            f"Close price mismatch between raw history and {name}.pkl",
        )

        enriched = original.join(features)
        require(
            enriched.index.equals(original.index),
            f"Index misalignment after joining momentum features on {name}",
        )
        require(
            len(enriched) == expected_size,
            f"Unexpected row count for {name}: {len(enriched)} != {expected_size}",
        )
        require(
            len(enriched.columns) == len(original.columns) + len(HORIZONS),
            f"Unexpected column count for {name}",
        )
        require(
            bool(np.isfinite(enriched.filter(like="feature").to_numpy()).all()),
            "Non-finite enriched features",
        )

        destination = PROCESSED / f"{name}_momentum.pkl"
        enriched.to_pickle(destination)
        LOGGER.info(
            "Saved %s %s (%s to %s)",
            destination.name,
            enriched.shape,
            enriched.index.min(),
            enriched.index.max(),
        )

    LOGGER.info("MOMENTUM DATASETS OK")


if __name__ == "__main__":
    main()

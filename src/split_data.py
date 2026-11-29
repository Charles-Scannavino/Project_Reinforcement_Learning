"""Split the 12-month training dataset into chronological V4 train/validation sets."""

from __future__ import annotations

import argparse
import logging
from collections.abc import Sequence

import pandas as pd

from src.rl_trading.config import (
    FINAL_TRAIN_END_EXCLUSIVE,
    PROCESSED,
    TRAIN_START,
    WINDOWS,
)
from src.rl_trading.io import require

LOGGER = logging.getLogger(__name__)


def build_parser() -> argparse.ArgumentParser:
    """Build the CLI parser for chronological train/validation splitting."""
    return argparse.ArgumentParser(description=__doc__)


def main(argv: Sequence[str] | None = None) -> None:
    """Create non-overlapping V4 inner train (8016h) and validation (744h) pickles."""
    if not logging.getLogger().handlers:
        logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")

    build_parser().parse_args(argv)

    train = pd.read_pickle(PROCESSED / "train.pkl")
    v4 = WINDOWS["V4"]

    split_date = pd.Timestamp(v4.validation_start, tz="UTC")
    start = pd.Timestamp(TRAIN_START, tz="UTC")
    end = pd.Timestamp(FINAL_TRAIN_END_EXCLUSIVE, tz="UTC")

    expected = pd.date_range(start, end, freq="h", inclusive="left")
    require(train.index.equals(expected), "Invalid 12-month training chronology")

    train_inner = train.loc[train.index < split_date].copy()
    validation = train.loc[train.index >= split_date].copy()

    require(
        len(train_inner) == v4.train_steps,
        f"Unexpected train_inner length: {len(train_inner)} != {v4.train_steps}",
    )
    require(
        len(validation) == v4.validation_steps,
        f"Unexpected validation length: {len(validation)} != {v4.validation_steps}",
    )
    require(
        train_inner.index.max() < validation.index.min(),
        "Chronological overlap between train_inner and validation",
    )

    train_inner.to_pickle(PROCESSED / "train_inner.pkl")
    validation.to_pickle(PROCESSED / "validation.pkl")

    LOGGER.info(
        "Training: %d (%s to %s)",
        len(train_inner),
        train_inner.index.min(),
        train_inner.index.max(),
    )
    LOGGER.info(
        "Validation: %d (%s to %s)",
        len(validation),
        validation.index.min(),
        validation.index.max(),
    )
    LOGGER.info("DATA SPLIT OK")


if __name__ == "__main__":
    main()

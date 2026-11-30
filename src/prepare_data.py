"""Download, validate, and featurize hourly BTC/USDT candles from Binance.

Implements the official course chronological split (12-month training window plus
1-month official evaluation window, preceded by a 7-day causal feature warmup).
Adds exponential-backoff retries on network calls, preserves cached raw files
without rewriting them, and logs/verifies raw dataset SHA-256 checksums.
"""

from __future__ import annotations

import argparse
import json
import logging
import ssl
import time
from collections.abc import Sequence
from typing import Any
from urllib.error import URLError
from urllib.parse import urlencode
from urllib.request import urlopen

import certifi
import numpy as np
import pandas as pd

from src.rl_trading.config import (
    DATA,
    EVAL,
    EVAL_END_EXCLUSIVE,
    EVAL_START,
    PROCESSED,
    TRAIN_START,
)
from src.rl_trading.io import require, sha256_file

LOGGER = logging.getLogger(__name__)
BINANCE_KLINES_URL = "https://data-api.binance.vision/api/v3/klines"
MAX_RETRY_ATTEMPTS = 3
RETRY_BASE_DELAY_SECONDS = 1.0


def validate_hourly(
    frame: pd.DataFrame,
    start: pd.Timestamp,
    end: pd.Timestamp,
    label: str,
) -> None:
    """Validate hourly OHLCV continuity, monotonicity, finiteness, and bounds."""
    expected = pd.date_range(start, end, freq="h", inclusive="left")
    missing = expected.difference(frame.index)
    unexpected = frame.index.difference(expected)
    if (
        frame.empty
        or frame.index.has_duplicates
        or not frame.index.is_monotonic_increasing
        or len(missing)
        or len(unexpected)
    ):
        raise ValueError(
            f"{label}: incomplete/invalid hourly data; "
            f"missing={len(missing)}, unexpected={len(unexpected)}, "
            f"first missing={missing[:5].tolist()}"
        )

    values = frame[["open", "high", "low", "close", "volume"]]
    require(
        bool(np.isfinite(values.to_numpy()).all()),
        f"{label}: non-finite OHLCV values",
    )
    invalid_ohlcv = (
        (values[["open", "high", "low", "close"]] <= 0).any().any()
        or (values["volume"] < 0).any()
        or (values["high"] < values[["open", "low", "close"]].max(axis=1)).any()
        or (values["low"] > values[["open", "high", "close"]].min(axis=1)).any()
    )
    require(not bool(invalid_ohlcv), f"{label}: invalid OHLCV values")

    LOGGER.info(
        "%s: %s candles, %s to %s; no missing hours",
        label,
        f"{len(frame):,}",
        frame.index.min(),
        frame.index.max(),
    )


def _fetch_klines_batch(
    query: str,
    *,
    max_attempts: int = MAX_RETRY_ATTEMPTS,
    base_delay: float = RETRY_BASE_DELAY_SECONDS,
) -> list[Any]:
    """Fetch a single paginated Binance klines batch with exponential backoff."""
    url = f"{BINANCE_KLINES_URL}?{query}"
    ssl_ctx = ssl.create_default_context(cafile=certifi.where())

    last_error: Exception | None = None
    for attempt in range(1, max_attempts + 1):
        try:
            with urlopen(url, timeout=30, context=ssl_ctx) as response:
                batch = json.load(response)
            if not isinstance(batch, list) or not batch:
                raise RuntimeError(f"Binance returned no usable data: {batch!r}")
            return batch
        except (URLError, TimeoutError, OSError, json.JSONDecodeError) as exc:
            last_error = exc
            if attempt == max_attempts:
                break
            delay = base_delay * (2 ** (attempt - 1))
            LOGGER.warning(
                "Binance request failed (attempt %d/%d): %s; retrying in %.1fs",
                attempt,
                max_attempts,
                exc,
                delay,
            )
            time.sleep(delay)

    raise RuntimeError(
        f"Failed to fetch Binance klines after {max_attempts} attempts"
    ) from last_error


def _download_klines(start: pd.Timestamp, end: pd.Timestamp) -> pd.DataFrame:
    """Download continuous hourly BTC/USDT candles in ``[start, end)`` from Binance."""
    rows: list[Any] = []
    cursor = int(start.timestamp() * 1000)
    end_ms = int(end.timestamp() * 1000)

    while cursor < end_ms:
        query = urlencode(
            {
                "symbol": "BTCUSDT",
                "interval": "1h",
                "startTime": cursor,
                "endTime": end_ms - 1,
                "limit": 1000,
            }
        )
        batch = _fetch_klines_batch(query)
        next_cursor = int(batch[-1][0]) + 3_600_000
        require(
            next_cursor > cursor,
            "Binance pagination did not advance",
            exc_type=RuntimeError,
        )
        rows.extend(batch)
        cursor = next_cursor
        time.sleep(0.1)

    frame = pd.DataFrame(
        [row[1:6] for row in rows],
        columns=["open", "high", "low", "close", "volume"],
        dtype=float,
        index=pd.to_datetime([row[0] for row in rows], unit="ms", utc=True),
    )
    frame.index.name = "date_open"
    frame["date_close"] = pd.to_datetime([row[6] for row in rows], unit="ms", utc=True)
    return frame


def build_parser() -> argparse.ArgumentParser:
    """Build the CLI parser for dataset preparation."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--expected-sha256",
        default=None,
        help=(
            "Optional lowercase SHA-256 hex digest verified against the raw "
            "Binance pickle cache after loading or downloading."
        ),
    )
    return parser


def main(argv: Sequence[str] | None = None) -> None:
    """Prepare validated hourly training and evaluation pickle datasets."""
    if not logging.getLogger().handlers:
        logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")

    args = build_parser().parse_args(argv)

    DATA.mkdir(parents=True, exist_ok=True)
    EVAL.mkdir(parents=True, exist_ok=True)

    eval_start = pd.Timestamp(EVAL_START, tz="UTC")
    eval_end = pd.Timestamp(EVAL_END_EXCLUSIVE, tz="UTC")
    train_start = pd.Timestamp(TRAIN_START, tz="UTC")
    download_start = train_start - pd.Timedelta(days=7)

    data_path = (
        DATA / f"binance-BTCUSDT-1h-{download_start:%Y%m%d}-{eval_end:%Y%m%d}.pkl"
    )

    loaded_from_cache = data_path.exists()
    if loaded_from_cache:
        LOGGER.info("Loading cached raw candles from %s", data_path)
        df = pd.read_pickle(data_path)
    else:
        LOGGER.info("Downloading raw candles into %s", data_path)
        df = _download_klines(download_start, eval_end)

    validate_hourly(df, download_start, eval_end, "Downloaded data")
    if not loaded_from_cache:
        df.to_pickle(data_path)

    raw_sha256 = sha256_file(data_path)
    LOGGER.info("Raw dataset SHA-256: %s", raw_sha256)
    if args.expected_sha256 is not None:
        require(
            raw_sha256 == args.expected_sha256.lower(),
            f"Raw dataset SHA-256 mismatch: expected {args.expected_sha256.lower()}, "
            f"got {raw_sha256}",
        )

    # Causal base features matching the course notebook specification.
    df["feature_close"] = df["close"].pct_change()
    df["feature_open"] = df["open"] / df["close"]
    df["feature_high"] = df["high"] / df["close"]
    df["feature_low"] = df["low"] / df["close"]
    df["feature_volume"] = df["volume"] / df["volume"].rolling(7 * 24).max()
    df = df.replace([np.inf, -np.inf], np.nan).dropna()

    df_train = df.loc[(df.index >= train_start) & (df.index < eval_start)].copy()
    df_eval = df.loc[(df.index >= eval_start) & (df.index < eval_end)].copy()
    validate_hourly(df_train, train_start, eval_start, "Training")
    validate_hourly(df_eval, eval_start, eval_end, "Evaluation")
    require(df_train.index.max() < df_eval.index.min(), "Train/eval overlap")

    PROCESSED.mkdir(parents=True, exist_ok=True)
    df_train.to_pickle(PROCESSED / "train.pkl")
    df_eval.to_pickle(PROCESSED / "evaluation.pkl")

    LOGGER.info(
        "DATA PREPARATION OK (train=%d, eval=%d)",
        len(df_train),
        len(df_eval),
    )


if __name__ == "__main__":
    main()

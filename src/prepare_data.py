"""Prepare BTC/USDT data using the official course notebook."""

import json
import ssl
import time
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen

import certifi
import numpy as np
import pandas as pd


def main():
    # Support running from either the Project folder or the repository root.
    project_folder = Path(__file__).resolve().parents[1]
    data_folder = project_folder / "data"
    data_folder.mkdir(parents=True, exist_ok=True)
    eval_folder = project_folder / "eval"
    eval_folder.mkdir(parents=True, exist_ok=True)

    # Fixed evaluation window shared by all students; end is exclusive.
    EVAL_START = pd.Timestamp("2026-08-17", tz="UTC")
    EVAL_END = pd.Timestamp("2026-09-17", tz="UTC")
    TRAIN_START = EVAL_START - pd.DateOffset(years=1)
    DOWNLOAD_START = TRAIN_START - pd.Timedelta(days=7)
    data_path = (
        data_folder
        / f"binance-BTCUSDT-1h-{DOWNLOAD_START:%Y%m%d}-{EVAL_END:%Y%m%d}.pkl"
    )

    def validate_hourly(frame, start, end, label):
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
        if not np.isfinite(values.to_numpy()).all():
            raise ValueError(f"{label}: non-finite OHLCV values")
        if (
            (values[["open", "high", "low", "close"]] <= 0).any().any()
            or (values["volume"] < 0).any()
            or (values["high"] < values[["open", "low", "close"]].max(axis=1)).any()
            or (values["low"] > values[["open", "high", "close"]].min(axis=1)).any()
        ):
            raise ValueError(f"{label}: invalid OHLCV values")
        print(
            f"{label}: {len(frame):,} candles, {frame.index.min()} to {frame.index.max()}; no missing hours"
        )

    if data_path.exists():
        df = pd.read_pickle(data_path)
    else:
        rows = []
        cursor = int(DOWNLOAD_START.timestamp() * 1000)
        end_ms = int(EVAL_END.timestamp() * 1000)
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
            with urlopen(
                "https://data-api.binance.vision/api/v3/klines?" + query,
                timeout=30,
                context=ssl.create_default_context(cafile=certifi.where()),
            ) as response:
                batch = json.load(response)
            if not isinstance(batch, list) or not batch:
                raise RuntimeError(
                    f"Binance returned no usable data at {cursor}: {batch}"
                )
            next_cursor = int(batch[-1][0]) + 3_600_000
            if next_cursor <= cursor:
                raise RuntimeError("Binance pagination did not advance")
            rows.extend(batch)
            cursor = next_cursor
            time.sleep(0.1)
        df = pd.DataFrame(
            [row[1:6] for row in rows],
            columns=["open", "high", "low", "close", "volume"],
            dtype=float,
            index=pd.to_datetime([row[0] for row in rows], unit="ms", utc=True),
        )
        df.index.name = "date_open"
        df["date_close"] = pd.to_datetime([row[6] for row in rows], unit="ms", utc=True)

    validate_hourly(df, DOWNLOAD_START, EVAL_END, "Downloaded data")
    df.to_pickle(data_path)

    # Causal features: all rolling windows use only present/past candles.
    df["feature_close"] = df["close"].pct_change()
    df["feature_open"] = df["open"] / df["close"]
    df["feature_high"] = df["high"] / df["close"]
    df["feature_low"] = df["low"] / df["close"]
    df["feature_volume"] = df["volume"] / df["volume"].rolling(7 * 24).max()
    df = df.replace([np.inf, -np.inf], np.nan).dropna()

    df_train = df.loc[(df.index >= TRAIN_START) & (df.index < EVAL_START)].copy()
    df_eval = df.loc[(df.index >= EVAL_START) & (df.index < EVAL_END)].copy()
    validate_hourly(df_train, TRAIN_START, EVAL_START, "Training")
    validate_hourly(df_eval, EVAL_START, EVAL_END, "Evaluation")
    assert df_train.index.max() < df_eval.index.min(), "Train/eval overlap"
    print(f"Validated data saved to {data_path}")

    processed_folder = data_folder / "processed"
    processed_folder.mkdir(parents=True, exist_ok=True)

    df_train.to_pickle(processed_folder / "train.pkl")
    df_eval.to_pickle(processed_folder / "evaluation.pkl")

    print("Training candles:", len(df_train))
    print("Evaluation candles:", len(df_eval))
    print("DATA PREPARATION OK")


if __name__ == "__main__":
    main()

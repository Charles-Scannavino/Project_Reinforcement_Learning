"""Create causal momentum features for experiment E2."""

from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
PROCESSED = DATA / "processed"

HORIZONS = (6, 24, 168)

RAW_PATH = DATA / "binance-BTCUSDT-1h-20250810-20260917.pkl"


def momentum_features(close):
    return pd.DataFrame(
        {
            f"feature_momentum_{h}h": close.pct_change(periods=h, fill_method=None)
            for h in HORIZONS
        },
        index=close.index,
    )


def main():
    raw = pd.read_pickle(RAW_PATH)

    start = pd.Timestamp("2025-08-10", tz="UTC")
    end = pd.Timestamp("2026-08-17", tz="UTC")

    raw = raw.loc[(raw.index >= start) & (raw.index < end)].copy()

    expected = pd.date_range(start, end, freq="h", inclusive="left")

    if not raw.index.equals(expected):
        raise ValueError("Invalid momentum history")

    close = raw["close"]

    if not np.isfinite(close.to_numpy()).all():
        raise ValueError("Invalid close values")

    if (close <= 0).any():
        raise ValueError("Non-positive prices")

    features = momentum_features(close)

    for name, expected_size in [
        ("train_inner", 8016),
        ("validation", 744),
    ]:
        original = pd.read_pickle(PROCESSED / f"{name}.pkl")

        pd.testing.assert_series_equal(
            original["close"],
            close.reindex(original.index),
        )

        enriched = original.join(features)

        assert enriched.index.equals(original.index)
        assert len(enriched) == expected_size
        assert len(enriched.columns) == len(original.columns) + 3

        if not np.isfinite(enriched.filter(like="feature").to_numpy()).all():
            raise ValueError("Non-finite enriched features")

        destination = PROCESSED / f"{name}_momentum.pkl"

        enriched.to_pickle(destination)

        print(name, enriched.shape)
        print("Start:", enriched.index.min())
        print("End:", enriched.index.max())
        print(enriched[list(features.columns)].head(3))

    print("MOMENTUM DATASETS OK")


if __name__ == "__main__":
    main()

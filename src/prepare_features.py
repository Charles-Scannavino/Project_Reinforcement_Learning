"""Prepare causal E12 features without changing historical datasets."""

from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
PROCESSED = DATA / "processed"
RAW_PATH = DATA / "binance-BTCUSDT-1h-20250810-20260917.pkl"
START = pd.Timestamp("2025-08-10", tz="UTC")
TRAIN_START = pd.Timestamp("2025-08-17", tz="UTC")
END = pd.Timestamp("2026-08-17", tz="UTC")
OHLCV = ["open", "high", "low", "close", "volume"]
BASE_FEATURES = [
    f"feature_{name}" for name in ("close", "open", "high", "low", "volume")
]

GROUPS = {
    "e12_returns": tuple(f"feature_return_lag_{h}h" for h in (1, 3, 6)),
    "e12_trend": tuple(
        f"feature_{kind}_{h}h" for kind in ("sma", "ema") for h in (12, 48)
    ),
    "e12_rsi": tuple(f"feature_rsi_{h}h" for h in (14, 48)),
    "e12_volatility": tuple(f"feature_volatility_{h}h" for h in (24, 168))
    + tuple(f"feature_atr_{h}h" for h in (14, 48)),
    "e12_macd": ("feature_macd", "feature_macd_signal", "feature_macd_hist"),
    "e12_volume": (
        "feature_volume_rel_24h",
        "feature_volume_rel_168h",
        "feature_volume_log_change",
    ),
    "e12_candles": (
        "feature_candle_body",
        "feature_candle_range",
        "feature_upper_wick",
        "feature_lower_wick",
    ),
}
FEATURE_COLUMNS = {
    **GROUPS,
    "e12_combined": tuple(col for cols in GROUPS.values() for col in cols),
    "e12_momentum": tuple(f"feature_momentum_{h}h" for h in (6, 24, 168)),
}
E12_FEATURE_SETS = tuple(FEATURE_COLUMNS)


def safe_ratio(numerator, denominator, *, zero_value=0.0):
    """Handle zero denominators without filling missing warm-up observations."""
    return (numerator / denominator.where(denominator != 0)).mask(
        denominator == 0, zero_value
    )


def compute_features(raw):
    """All features at row t use only candles through t (closed-candle convention)."""
    close = raw["close"]
    op = raw["open"]
    high = raw["high"]
    low = raw["low"]
    volume = raw["volume"]
    ret = close.pct_change(fill_method=None)
    log_ret = np.log(close).diff()
    out = {}

    for h in (1, 3, 6):
        out[f"feature_return_lag_{h}h"] = ret.shift(h)
    for h in (12, 48):
        out[f"feature_sma_{h}h"] = close / close.rolling(h).mean() - 1
        ema = close.ewm(span=h, adjust=False, min_periods=h).mean()
        out[f"feature_ema_{h}h"] = close / ema - 1
    delta = close.diff()
    for h in (14, 48):
        gain = delta.clip(lower=0).ewm(alpha=1 / h, adjust=False, min_periods=h).mean()
        loss = (
            (-delta.clip(upper=0)).ewm(alpha=1 / h, adjust=False, min_periods=h).mean()
        )
        out[f"feature_rsi_{h}h"] = safe_ratio(gain, gain + loss, zero_value=0.5)
    for h in (24, 168):
        out[f"feature_volatility_{h}h"] = log_ret.rolling(h).std(ddof=0)
    previous = close.shift(1)
    true_range = pd.concat(
        [high - low, (high - previous).abs(), (low - previous).abs()], axis=1
    ).max(axis=1)
    for h in (14, 48):
        out[f"feature_atr_{h}h"] = (
            true_range.ewm(alpha=1 / h, adjust=False, min_periods=h).mean() / close
        )
    macd = (
        close.ewm(span=12, adjust=False, min_periods=12).mean()
        - close.ewm(span=26, adjust=False, min_periods=26).mean()
    )
    signal = macd.ewm(span=9, adjust=False, min_periods=9).mean()
    out["feature_macd"] = macd / close
    out["feature_macd_signal"] = signal / close
    out["feature_macd_hist"] = (macd - signal) / close
    for h in (24, 168):
        out[f"feature_volume_rel_{h}h"] = safe_ratio(volume, volume.rolling(h).mean())
    out["feature_volume_log_change"] = np.log1p(volume).diff()
    out["feature_candle_body"] = (close - op) / close
    out["feature_candle_range"] = (high - low) / close
    out["feature_upper_wick"] = (
        high - pd.concat([op, close], axis=1).max(axis=1)
    ) / close
    out["feature_lower_wick"] = (
        pd.concat([op, close], axis=1).min(axis=1) - low
    ) / close
    for h in (6, 24, 168):
        out[f"feature_momentum_{h}h"] = close.pct_change(h, fill_method=None)
    return pd.DataFrame(out, index=raw.index)


def build_datasets(raw, base):
    """Use only development history and preserve all historical base columns."""
    raw = raw.loc[(raw.index >= START) & (raw.index < END)].copy()
    expected_raw = pd.date_range(START, END, freq="h", inclusive="left")
    expected_base = pd.date_range(TRAIN_START, END, freq="h", inclusive="left")
    if not raw.index.equals(expected_raw) or not base.index.equals(expected_base):
        raise ValueError("Invalid E12 chronology")
    if not np.isfinite(raw[OHLCV].to_numpy()).all():
        raise ValueError("Non-finite OHLCV")
    if (
        (raw[OHLCV[:4]] <= 0).any().any()
        or (raw["volume"] < 0).any()
        or (raw["high"] < raw[["open", "low", "close"]].max(axis=1)).any()
        or (raw["low"] > raw[["open", "high", "close"]].min(axis=1)).any()
    ):
        raise ValueError("Invalid OHLCV")
    pd.testing.assert_frame_equal(
        base[OHLCV + ["date_close"]], raw.loc[base.index, OHLCV + ["date_close"]]
    )
    if list(base.filter(like="feature_").columns) != BASE_FEATURES:
        raise ValueError("Unexpected base features")
    features = compute_features(raw).loc[base.index]
    if not np.isfinite(features.to_numpy()).all():
        raise ValueError("Non-finite E12 features after warm-up")
    datasets = {}
    for name, columns in FEATURE_COLUMNS.items():
        frame = base.join(features[list(columns)])
        if not np.isfinite(frame.filter(like="feature_").to_numpy()).all():
            raise ValueError(f"Non-finite features: {name}")
        pd.testing.assert_frame_equal(frame[base.columns], base)
        datasets[name] = frame
    return datasets


def main():
    paths = {name: PROCESSED / f"train_{name}.pkl" for name in E12_FEATURE_SETS}
    if any(path.exists() for path in paths.values()):
        raise FileExistsError("E12 feature datasets already exist; refusing overwrite")
    raw = pd.read_pickle(RAW_PATH)
    base = pd.read_pickle(PROCESSED / "train.pkl")
    datasets = build_datasets(raw, base)
    for split in ("train_inner", "validation"):
        old = pd.read_pickle(PROCESSED / f"{split}_momentum.pkl")
        pd.testing.assert_frame_equal(datasets["e12_momentum"].loc[old.index], old)
    for name, frame in datasets.items():
        frame.to_pickle(paths[name])
        pd.testing.assert_frame_equal(pd.read_pickle(paths[name]), frame)
        print(
            name,
            frame.shape,
            "observation:",
            len(BASE_FEATURES) + len(FEATURE_COLUMNS[name]) + 2,
        )
    print("E12 FEATURE DATASETS OK")


if __name__ == "__main__":
    main()

"""Causal E12 features, chronology, environment and final-model protection."""

import numpy as np
import pandas as pd
import pytest

from src.prepare_features import (
    BASE_FEATURES,
    FEATURE_COLUMNS,
    PROCESSED,
    build_datasets,
    compute_features,
)


def synthetic_candles(index):
    t = np.arange(len(index), dtype=float)
    close = 100 + 0.02 * t + 2 * np.sin(t / 7)
    op = close * (1 + 0.001 * np.cos(t))
    return pd.DataFrame(
        {
            "open": op,
            "high": np.maximum(op, close) * 1.003,
            "low": np.minimum(op, close) * 0.997,
            "close": close,
            "volume": 100 + 20 * np.cos(t / 11),
            "date_close": index + pd.Timedelta(hours=1) - pd.Timedelta(milliseconds=1),
        },
        index=index,
    )


@pytest.fixture(scope="module")
def e12_processed_dir(tmp_path_factory):
    """Use real E12 data when available, otherwise generate synthetic data."""
    from src.prepare_features import END, START, TRAIN_START

    required = [
        "train.pkl",
        "train_inner.pkl",
        "validation.pkl",
        "train_inner_momentum.pkl",
        "validation_momentum.pkl",
        *(f"train_{name}.pkl" for name in FEATURE_COLUMNS),
    ]

    if all((PROCESSED / name).is_file() for name in required):
        return PROCESSED

    folder = tmp_path_factory.mktemp("e12_processed")

    raw = synthetic_candles(pd.date_range(START, END, freq="h", inclusive="left"))

    base = raw.loc[raw.index >= TRAIN_START].copy()

    for column in BASE_FEATURES:
        base[column] = 0.1

    datasets = build_datasets(raw, base)

    validation_start = pd.Timestamp("2026-07-17", tz="UTC")

    inner = base.loc[base.index < validation_start]
    validation = base.loc[base.index >= validation_start]

    base.to_pickle(folder / "train.pkl")
    inner.to_pickle(folder / "train_inner.pkl")
    validation.to_pickle(folder / "validation.pkl")

    for name, frame in datasets.items():
        frame.to_pickle(folder / f"train_{name}.pkl")

    momentum = datasets["e12_momentum"]

    momentum.loc[inner.index].to_pickle(folder / "train_inner_momentum.pkl")

    momentum.loc[validation.index].to_pickle(folder / "validation_momentum.pkl")

    return folder


@pytest.fixture
def e12_data(e12_processed_dir, monkeypatch):
    """Redirect only the current test environment."""
    from src import trading_env

    monkeypatch.setattr(trading_env, "DATA", e12_processed_dir)

    return e12_processed_dir


@pytest.mark.parametrize("cut", [168, 250, 399])
def test_causal_prefix(cut):
    raw = synthetic_candles(pd.date_range("2025-01-01", periods=500, freq="h"))
    changed = raw.copy()
    changed.loc[
        changed.index[cut + 1 :], ["open", "high", "low", "close", "volume"]
    ] *= 7
    actual = compute_features(raw).iloc[: cut + 1]
    pd.testing.assert_frame_equal(actual, compute_features(changed).iloc[: cut + 1])
    pd.testing.assert_frame_equal(actual, compute_features(raw.iloc[: cut + 1]))
    assert np.isfinite(actual.iloc[168:].to_numpy()).all()


def test_indicator_definitions():
    raw = synthetic_candles(pd.date_range("2025-01-01", periods=500, freq="h"))
    f = compute_features(raw)
    c = raw["close"]
    t = 300
    assert f.iloc[t]["feature_return_lag_3h"] == pytest.approx(
        c.iloc[t - 3] / c.iloc[t - 4] - 1
    )
    assert f.iloc[t]["feature_sma_12h"] == pytest.approx(
        c.iloc[t] / c.iloc[t - 11 : t + 1].mean() - 1
    )
    assert f.iloc[t]["feature_momentum_168h"] == pytest.approx(
        c.iloc[t] / c.iloc[t - 168] - 1
    )
    assert f.iloc[t]["feature_macd_hist"] == pytest.approx(
        f.iloc[t]["feature_macd"] - f.iloc[t]["feature_macd_signal"]
    )
    assert f.iloc[t]["feature_volatility_168h"] == pytest.approx(
        np.log(c).diff().iloc[t - 167 : t + 1].std(ddof=0)
    )
    assert (
        f.iloc[168:][["feature_rsi_14h", "feature_rsi_48h"]]
        .apply(lambda s: s.between(0, 1))
        .all()
        .all()
    )
    assert (
        (
            f.iloc[168:][
                [
                    "feature_atr_14h",
                    "feature_atr_48h",
                    "feature_upper_wick",
                    "feature_lower_wick",
                ]
            ]
            >= 0
        )
        .all()
        .all()
    )


def test_flat_price_zero_volume():
    raw = synthetic_candles(pd.date_range("2025-01-01", periods=500, freq="h"))
    raw[["open", "high", "low", "close"]] = 100.0
    raw["volume"] = 0.0
    f = compute_features(raw).iloc[168:]
    assert np.isfinite(f.to_numpy()).all()
    assert (f[["feature_rsi_14h", "feature_rsi_48h"]] == 0.5).all().all()
    assert (f.drop(columns=["feature_rsi_14h", "feature_rsi_48h"]) == 0).all().all()


def test_feature_counts():
    assert list(map(len, FEATURE_COLUMNS.values())) == [3, 4, 2, 4, 3, 3, 4, 23, 3]
    assert len(set(FEATURE_COLUMNS["e12_combined"])) == 23


def test_build_synthetic():
    from src.prepare_features import END, START, TRAIN_START

    raw = synthetic_candles(pd.date_range(START, END, freq="h", inclusive="left"))
    base = raw.loc[raw.index >= TRAIN_START].copy()
    for column in BASE_FEATURES:
        base[column] = 0.1
    datasets = build_datasets(raw, base)
    assert len(datasets) == 9
    for name, frame in datasets.items():
        assert len(frame) == 8760
        assert list(frame.columns) == list(base.columns) + list(FEATURE_COLUMNS[name])
        pd.testing.assert_frame_equal(frame[base.columns], base)
    with pytest.raises(ValueError, match="chronology"):
        build_datasets(raw.iloc[1:], base)


@pytest.mark.parametrize("name", FEATURE_COLUMNS)
@pytest.mark.parametrize("window", ["V1", "V2", "V3", "V4"])
def test_e12_environments(name, window, e12_data):
    from src.trading_env import load_window_data, make_env

    for split in ("train", "validation"):
        base = load_window_data(split, window=window)
        frame = load_window_data(split, feature_set=name, window=window)
        pd.testing.assert_frame_equal(frame[base.columns], base)
        assert list(frame.columns) == list(base.columns) + list(FEATURE_COLUMNS[name])
        assert np.isfinite(frame.filter(like="feature_").to_numpy()).all()
        env = make_env(split, feature_set=name, window=window)
        try:
            obs, _ = env.reset(seed=42)
            assert obs.shape == (7 + len(FEATURE_COLUMNS[name]),)
            assert np.isfinite(obs).all()
            assert env.action_space.n == 5
            next_obs, reward, _, _, _ = env.step(1)
            assert np.isfinite(next_obs).all()
            assert np.isfinite(reward)
        finally:
            env.close()


def test_e12_momentum_preserved(e12_data):
    new = pd.read_pickle(e12_data / "train_e12_momentum.pkl")
    for split in ("train_inner", "validation"):
        old = pd.read_pickle(e12_data / f"{split}_momentum.pkl")
        pd.testing.assert_frame_equal(new.loc[old.index], old)


@pytest.mark.parametrize("name", FEATURE_COLUMNS)
def test_e12_final_protection(name):
    from src.train import main

    with pytest.raises(ValueError, match="Final training requires base features"):
        main(
            ["--run-id", "e12_protection_test", "--feature-set", name],
            final_training=True,
        )

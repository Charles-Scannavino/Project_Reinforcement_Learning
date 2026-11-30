"""Hermetic unit and integration tests for validation, baselines, and data pipeline."""

from __future__ import annotations

import io
import json
import sys
from pathlib import Path
from types import ModuleType
from urllib.parse import parse_qs, urlparse

import numpy as np
import pandas as pd
import pytest

from src import prepare_data, split_data, validation
from src.agents.baselines import (
    BuyAndHoldAgent,
    CashAgent,
    RandomAgent,
    ShortAgent,
)
from src.trading_env import POSITIONS, _make_env

RAW_FILENAME = "binance-BTCUSDT-1h-20250810-20260917.pkl"
RAW_START = "2025-08-10"
RAW_HOURS = 168 + 8760 + 744


def _redirect_module_root(
    monkeypatch: pytest.MonkeyPatch,
    module: ModuleType,
    root: Path,
) -> None:
    """Point a pipeline module at an isolated ``tmp_path`` workspace."""
    module_file = getattr(module, "__file__", None)
    if module_file is not None:
        monkeypatch.setattr(
            module,
            "__file__",
            str(root / "src" / Path(module_file).name),
        )
    if hasattr(module, "ROOT"):
        monkeypatch.setattr(module, "ROOT", root)
    if hasattr(module, "DATA"):
        monkeypatch.setattr(module, "DATA", root / "data")
    if hasattr(module, "PROCESSED"):
        monkeypatch.setattr(module, "PROCESSED", root / "data" / "processed")
    if hasattr(module, "EVAL"):
        monkeypatch.setattr(module, "EVAL", root / "eval")
    if hasattr(module, "RAW_PATH"):
        monkeypatch.setattr(module, "RAW_PATH", root / "data" / RAW_FILENAME)
    monkeypatch.setattr(sys, "argv", [module.__name__])


def test_static_baseline_agents_return_expected_action_indices() -> None:
    """Verify deterministic static reference policies map to canonical exposures."""
    obs = np.zeros(7, dtype=np.float32)

    assert ShortAgent().choose_action_eval(obs) == POSITIONS.index(-1)
    assert CashAgent().choose_action_eval(obs) == POSITIONS.index(0)
    assert BuyAndHoldAgent().choose_action_eval(obs) == POSITIONS.index(1)


def test_random_baseline_agent_determinism_and_bounds() -> None:
    """Verify ``RandomAgent`` reproduces identical trajectories per seed."""
    obs = np.zeros(7, dtype=np.float32)
    agent_a = RandomAgent(n_actions=5, seed=42)
    agent_b = RandomAgent(n_actions=5, seed=42)
    agent_c = RandomAgent(n_actions=5, seed=99)

    seq_a = [agent_a.choose_action_eval(obs) for _ in range(50)]
    seq_b = [agent_b.choose_action_eval(obs) for _ in range(50)]
    seq_c = [agent_c.choose_action_eval(obs) for _ in range(50)]

    assert seq_a == seq_b
    assert seq_a != seq_c
    assert all(isinstance(action, int) and 0 <= action < 5 for action in seq_a)

    narrow = RandomAgent(n_actions=3, seed=7)
    narrow_seq = [narrow.choose_action_eval(obs) for _ in range(40)]
    assert all(0 <= action < 3 for action in narrow_seq)


def test_evaluate_validation_on_synthetic_environment(
    monkeypatch: pytest.MonkeyPatch,
    make_synthetic_ohlcv,
) -> None:
    """Verify ``evaluate_validation`` metrics, counts, and determinism offline."""
    val_df = make_synthetic_ohlcv(n_hours=60, start="2026-07-17", seed=123)
    expected_steps = len(val_df) - 1

    def synthetic_make_env(
        split: str,
        feature_set: str = "base",
        window: str = "V4",
        positions: list[float] | None = None,
        **_kwargs: object,
    ):
        assert split == "validation"
        return _make_env(val_df, positions=positions)

    monkeypatch.setattr(validation, "make_env", synthetic_make_env)

    cash_result = validation.evaluate_validation(CashAgent(), seed=42)
    assert cash_result["steps"] == expected_steps
    assert cash_result["portfolio_return"] == pytest.approx(0.0)
    assert cash_result["excess_return"] == pytest.approx(
        cash_result["portfolio_return"] - cash_result["market_return"]
    )
    assert cash_result["action_changes"] == 0
    assert cash_result["action_1_count"] == expected_steps
    assert cash_result["truncated"]
    assert not cash_result["terminated"]

    bah_result = validation.evaluate_validation(BuyAndHoldAgent(), seed=42)
    assert bah_result["steps"] == expected_steps
    assert bah_result["action_3_count"] == expected_steps
    assert bah_result["action_changes"] == 1
    assert np.isfinite(bah_result["portfolio_return"])
    assert np.isfinite(bah_result["total_reward"])

    rand_a = validation.evaluate_validation(RandomAgent(seed=42), seed=42)
    rand_b = validation.evaluate_validation(RandomAgent(seed=42), seed=42)
    for key in (
        "portfolio_return",
        "market_return",
        "excess_return",
        "steps",
        "total_reward",
        "action_changes",
    ):
        assert rand_a[key] == pytest.approx(rand_b[key])


def test_evaluate_validation_rejects_invalid_action_and_nonfinite_reward(
    monkeypatch: pytest.MonkeyPatch,
    make_synthetic_ohlcv,
) -> None:
    """Verify ``evaluate_validation`` guards against out-of-range actions and NaNs."""
    val_df = make_synthetic_ohlcv(n_hours=24, start="2026-07-17", seed=5)
    monkeypatch.setattr(
        validation,
        "make_env",
        lambda *_args, **_kwargs: _make_env(val_df),
    )

    class InvalidActionAgent:
        def choose_action_eval(self, state: np.ndarray) -> int:
            return 99

    with pytest.raises(ValueError, match="Invalid action"):
        validation.evaluate_validation(InvalidActionAgent(), seed=42)

    class NaNRewardEnv:
        def __init__(self) -> None:
            self.action_space = _make_env(val_df).action_space
            self.closed = False

        def reset(self, seed: int | None = None):
            return np.zeros(7, dtype=np.float32), {}

        def step(self, action: int):
            return np.zeros(7, dtype=np.float32), float("nan"), False, False, {}

        def close(self) -> None:
            self.closed = True

    bad_env = NaNRewardEnv()
    monkeypatch.setattr(validation, "make_env", lambda *_args, **_kwargs: bad_env)
    with pytest.raises(RuntimeError, match="Non-finite validation reward"):
        validation.evaluate_validation(CashAgent(), seed=42)
    assert bad_env.closed


def test_prepare_data_causal_features_and_no_future_leakage(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    make_synthetic_ohlcv,
) -> None:
    """Verify ``prepare_data.main`` computes causal base features with zero leakage."""
    raw = make_synthetic_ohlcv(
        n_hours=RAW_HOURS,
        start=RAW_START,
        seed=42,
        include_features=False,
    )

    run_a = tmp_path / "run_a"
    (run_a / "data").mkdir(parents=True)
    raw.to_pickle(run_a / "data" / RAW_FILENAME)
    _redirect_module_root(monkeypatch, prepare_data, run_a)
    prepare_data.main()

    train_a = pd.read_pickle(run_a / "data" / "processed" / "train.pkl")
    eval_a = pd.read_pickle(run_a / "data" / "processed" / "evaluation.pkl")

    assert train_a.shape == (8760, 11)
    assert eval_a.shape == (744, 11)
    assert train_a.index.max() < eval_a.index.min()

    # Check exact causal feature equations against the full raw series.
    expected_close = raw["close"].pct_change().loc[train_a.index]
    expected_vol = (raw["volume"] / raw["volume"].rolling(7 * 24).max()).loc[
        train_a.index
    ]
    pd.testing.assert_series_equal(
        train_a["feature_close"], expected_close, check_names=False
    )
    pd.testing.assert_series_equal(
        train_a["feature_volume"], expected_vol, check_names=False
    )
    np.testing.assert_allclose(
        train_a["feature_open"], train_a["open"] / train_a["close"]
    )
    np.testing.assert_allclose(
        train_a["feature_high"], train_a["high"] / train_a["close"]
    )
    np.testing.assert_allclose(
        train_a["feature_low"], train_a["low"] / train_a["close"]
    )

    # Perturbing all evaluation candles must never alter a single training row.
    perturbed = raw.copy()
    eval_mask = perturbed.index >= pd.Timestamp("2026-08-17", tz="UTC")
    perturbed.loc[eval_mask, ["open", "high", "low", "close"]] *= 2.5
    perturbed.loc[eval_mask, "volume"] *= 10.0

    run_b = tmp_path / "run_b"
    (run_b / "data").mkdir(parents=True)
    perturbed.to_pickle(run_b / "data" / RAW_FILENAME)
    _redirect_module_root(monkeypatch, prepare_data, run_b)
    prepare_data.main()

    train_b = pd.read_pickle(run_b / "data" / "processed" / "train.pkl")
    pd.testing.assert_frame_equal(train_a, train_b)


@pytest.mark.parametrize(
    ("corruption", "match"),
    [
        ("missing_hour", "incomplete/invalid hourly data"),
        ("duplicate_timestamp", "incomplete/invalid hourly data"),
        ("nonfinite_close", "non-finite OHLCV values"),
        ("nonpositive_price", "invalid OHLCV values"),
        ("negative_volume", "invalid OHLCV values"),
        ("high_below_close", "invalid OHLCV values"),
    ],
)
def test_prepare_data_validate_hourly_error_cases(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    make_synthetic_ohlcv,
    corruption: str,
    match: str,
) -> None:
    """Verify ``validate_hourly`` rejects incomplete, NaN, and inconsistent candles."""
    raw = make_synthetic_ohlcv(
        n_hours=RAW_HOURS,
        start=RAW_START,
        seed=7,
        include_features=False,
    )

    if corruption == "missing_hour":
        raw = raw.iloc[:-1]
    elif corruption == "duplicate_timestamp":
        raw = pd.concat([raw, raw.iloc[[-1]]])
    elif corruption == "nonfinite_close":
        raw.iloc[100, raw.columns.get_loc("close")] = np.nan
    elif corruption == "nonpositive_price":
        raw.iloc[100, raw.columns.get_loc("low")] = 0.0
    elif corruption == "negative_volume":
        raw.iloc[100, raw.columns.get_loc("volume")] = -1.0
    elif corruption == "high_below_close":
        raw.iloc[100, raw.columns.get_loc("high")] = raw.iloc[100]["close"] * 0.5

    (tmp_path / "data").mkdir(parents=True)
    raw.to_pickle(tmp_path / "data" / RAW_FILENAME)
    _redirect_module_root(monkeypatch, prepare_data, tmp_path)

    with pytest.raises(ValueError, match=match):
        prepare_data.main()


def test_prepare_data_mocked_http_pagination_and_empty_error(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    make_synthetic_ohlcv,
) -> None:
    """Verify Binance HTTP pagination and empty-payload failure without network."""
    raw = make_synthetic_ohlcv(
        n_hours=RAW_HOURS,
        start=RAW_START,
        seed=11,
        include_features=False,
    )
    open_ms = (raw.index.asi8 // 10**6).tolist()
    close_ms = (raw["date_close"].astype("int64") // 10**6).tolist()
    klines = [
        [
            open_ms[i],
            str(raw["open"].iat[i]),
            str(raw["high"].iat[i]),
            str(raw["low"].iat[i]),
            str(raw["close"].iat[i]),
            str(raw["volume"].iat[i]),
            close_ms[i],
        ]
        for i in range(len(raw))
    ]
    start_ms = open_ms[0]
    calls = 0

    def fake_urlopen(url: str, **_kwargs: object) -> io.BytesIO:
        nonlocal calls
        calls += 1
        params = parse_qs(urlparse(url).query)
        cursor = int(params["startTime"][0])
        limit = int(params["limit"][0])
        offset = (cursor - start_ms) // 3_600_000
        batch = klines[offset : offset + limit]
        return io.BytesIO(json.dumps(batch).encode("utf-8"))

    monkeypatch.setattr(prepare_data, "urlopen", fake_urlopen)
    monkeypatch.setattr(prepare_data.time, "sleep", lambda _seconds: None)
    _redirect_module_root(monkeypatch, prepare_data, tmp_path / "http_ok")

    prepare_data.main()

    assert calls == (RAW_HOURS + 999) // 1000
    assert (tmp_path / "http_ok" / "data" / RAW_FILENAME).is_file()
    train_df = pd.read_pickle(tmp_path / "http_ok" / "data" / "processed" / "train.pkl")
    eval_df = pd.read_pickle(
        tmp_path / "http_ok" / "data" / "processed" / "evaluation.pkl"
    )
    assert len(train_df) == 8760
    assert len(eval_df) == 744

    # Empty response from Binance API must fail explicitly.
    monkeypatch.setattr(
        prepare_data,
        "urlopen",
        lambda _url, **_kwargs: io.BytesIO(b"[]"),
    )
    _redirect_module_root(monkeypatch, prepare_data, tmp_path / "http_empty")
    with pytest.raises(RuntimeError, match="no usable data"):
        prepare_data.main()


def test_split_data_chronological_invariants_and_rejection(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    make_synthetic_ohlcv,
) -> None:
    """Verify ``split_data.main`` splits train.pkl without overlap and checks gaps."""
    full_train = make_synthetic_ohlcv(
        n_hours=8760,
        start="2025-08-17",
        seed=42,
        include_features=True,
    )
    processed = tmp_path / "ok" / "data" / "processed"
    processed.mkdir(parents=True)
    full_train.to_pickle(processed / "train.pkl")

    _redirect_module_root(monkeypatch, split_data, tmp_path / "ok")
    split_data.main()

    train_inner = pd.read_pickle(processed / "train_inner.pkl")
    val_df = pd.read_pickle(processed / "validation.pkl")

    assert len(train_inner) == 8016
    assert len(val_df) == 744
    assert train_inner.index.max() < val_df.index.min()
    assert val_df.index.min() - train_inner.index.max() == pd.Timedelta(hours=1)
    assert train_inner.index.intersection(val_df.index).empty
    pd.testing.assert_frame_equal(pd.concat([train_inner, val_df]), full_train)

    # Corrupted chronology (missing final candle) must be rejected.
    bad_processed = tmp_path / "bad" / "data" / "processed"
    bad_processed.mkdir(parents=True)
    full_train.iloc[:-1].to_pickle(bad_processed / "train.pkl")
    _redirect_module_root(monkeypatch, split_data, tmp_path / "bad")

    with pytest.raises((AssertionError, ValueError)):
        split_data.main()

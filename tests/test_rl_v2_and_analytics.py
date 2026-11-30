"""Offline unit and integration tests for RL V2 features and DRY analytics."""

from __future__ import annotations

import itertools
import json
import math
from collections.abc import Callable
from pathlib import Path
from typing import Any

import gymnasium as gym
import numpy as np
import pandas as pd
import pytest
import torch
from torch import nn

from src import (
    analyze_robustness,
    analyze_v4_experiments,
    stress_test_costs,
    trading_env,
    train,
    validation,
)
from src.agents.baselines import (
    BuyAndHoldAgent,
    CashAgent,
    EMACrossoverAgent,
    MomentumSignAgent,
)
from src.agents.dqn import DQNAgent, QNetwork, ReplayBuffer
from src.agents.per import PrioritizedDoubleDQNAgent, PrioritizedReplayBuffer
from src.analyze_final import risk_metrics
from src.rl_trading.config import BORROW_INTEREST_RATE, POSITIONS, RESULTS
from src.rl_trading.diagnostics import (
    BASE_AGGREGATE_METRICS,
    aggregate_diagnostics,
    validate_risk_ratios,
)
from src.rl_trading.preprocessing import (
    LOG_SPREAD_FEATURES,
    CausalObservationNormalizer,
    compute_log_spread_features,
)
from src.rl_trading.stats import (
    annualized_sharpe,
    annualized_sortino,
    block_bootstrap_ci,
    calmar_ratio,
    deflated_sharpe_ratio,
    holm_bonferroni,
    max_drawdown,
    paired_wilcoxon_test,
)
from src.rl_trading.stress_test import (
    RealisticPortfolio,
    StressScenario,
    default_stress_scenarios,
    replay_trajectory,
    stress_test_history,
    summarize_stress_results,
)

# ---------------------------------------------------------------------------
# Shared test helpers
# ---------------------------------------------------------------------------


def _build_active_history(
    *,
    n_steps: int = 48,
    runs: tuple[str, ...] = ("run_a",),
) -> pd.DataFrame:
    """Create a deterministic active-turnover transaction history DataFrame."""
    cycle = (0.0, 1.0, -1.0, 2.0, 0.5, 0.0, -1.0, 1.0)
    rows: list[dict[str, Any]] = []
    for run_idx, run_name in enumerate(runs):
        base_price = 100.0 + 5.0 * run_idx
        prev_pos = 0.0
        for step in range(1, n_steps + 1):
            p_before = base_price * (1.0 + 0.004 * math.sin(step * 0.4 + run_idx))
            p_after = base_price * (1.0 + 0.004 * math.sin((step + 1) * 0.4 + run_idx))
            target = cycle[step % len(cycle)]
            rows.append(
                {
                    "run": run_name,
                    "window": "V4",
                    "experiment": "E5d",
                    "seed": 42 + run_idx,
                    "step": step,
                    "price_before": p_before,
                    "price_after": p_after,
                    "target_position": target,
                    "real_position_before": prev_pos,
                }
            )
            prev_pos = target
    return pd.DataFrame(rows)


def _populate_large_reward_transitions(
    buffer: ReplayBuffer,
    *,
    n_items: int = 16,
    state_size: int = 7,
    n_actions: int = 5,
    reward_magnitude: float = 500.0,
) -> None:
    """Fill a replay buffer with large-TD transitions to exercise gradient clipping."""
    rng = np.random.default_rng(123)
    for i in range(n_items):
        state = rng.normal(0.0, 1.0, size=state_size).astype(np.float32)
        next_state = rng.normal(0.0, 1.0, size=state_size).astype(np.float32)
        action = i % n_actions
        reward = reward_magnitude if i % 2 == 0 else -reward_magnitude
        buffer.add(state, action, reward, next_state, False)


def _grad_l2_norm(module: nn.Module) -> float:
    """Compute the global L2 norm across all parameter gradients of a module."""
    sq_sum = sum(
        float(param.grad.detach().pow(2).sum().item())
        for param in module.parameters()
        if param.grad is not None
    )
    return math.sqrt(sq_sum)


class _LiquidationStubEnv(gym.Env):
    """Minimal 3-step Gymnasium env that emits genuine termination on step 3."""

    def __init__(self, state_size: int = 7, n_actions: int = 5) -> None:
        super().__init__()
        self.observation_space = gym.spaces.Box(
            low=-10.0, high=10.0, shape=(state_size,), dtype=np.float32
        )
        self.action_space = gym.spaces.Discrete(n_actions)
        self._state_size = state_size
        self._step = 0

    def reset(
        self,
        *,
        seed: int | None = None,
        options: dict[str, Any] | None = None,
    ) -> tuple[np.ndarray, dict[str, Any]]:
        super().reset(seed=seed, options=options)
        self._step = 0
        return np.zeros(self._state_size, dtype=np.float32), {"position": 0}

    def step(
        self,
        action: int,
    ) -> tuple[np.ndarray, float, bool, bool, dict[str, Any]]:
        del action
        self._step += 1
        terminated = self._step == 3
        obs = np.full(self._state_size, float(self._step), dtype=np.float32)
        return obs, -0.1, terminated, False, {}

    def close(self) -> None:
        return None


# ---------------------------------------------------------------------------
# 1. Observation Preprocessing & Causality (src.rl_trading.preprocessing)
# ---------------------------------------------------------------------------


def test_log_spread_features_finite_and_strictly_causal(
    make_synthetic_ohlcv: Callable[..., pd.DataFrame],
) -> None:
    """Verify log-spread features are finite, sign-consistent, and strictly causal."""
    raw_df = make_synthetic_ohlcv(n_hours=240, seed=42, include_features=True)
    features_base = compute_log_spread_features(raw_df)

    feature_cols = [c for c in features_base.columns if c.startswith("feature_")]
    assert tuple(feature_cols) == LOG_SPREAD_FEATURES

    values = features_base[list(LOG_SPREAD_FEATURES)].to_numpy(dtype=np.float64)
    assert np.isfinite(values).all()
    assert (features_base["feature_high"] >= -1e-12).all()
    assert (features_base["feature_low"] <= 1e-12).all()
    assert (features_base["feature_volume"] >= 0.0).all()
    assert (features_base["feature_volatility_24h"] >= 0.0).all()
    assert (features_base["feature_volatility_168h"] >= 0.0).all()

    # Perturb candle t+1 strongly and verify all features at <= t are unchanged.
    pivot_t = 180
    perturbed = raw_df.copy()
    shock_idx = perturbed.index[pivot_t + 1]
    perturbed.loc[shock_idx, "open"] *= 2.1
    perturbed.loc[shock_idx, "high"] *= 3.0
    perturbed.loc[shock_idx, "low"] *= 0.4
    perturbed.loc[shock_idx, "close"] *= 2.5
    perturbed.loc[shock_idx, "volume"] *= 50.0

    features_perturbed = compute_log_spread_features(perturbed)
    np.testing.assert_array_equal(
        features_base.iloc[: pivot_t + 1][list(LOG_SPREAD_FEATURES)].to_numpy(),
        features_perturbed.iloc[: pivot_t + 1][list(LOG_SPREAD_FEATURES)].to_numpy(),
    )
    assert not np.allclose(
        features_base.iloc[pivot_t + 1][list(LOG_SPREAD_FEATURES)].to_numpy(
            dtype=float
        ),
        features_perturbed.iloc[pivot_t + 1][list(LOG_SPREAD_FEATURES)].to_numpy(
            dtype=float
        ),
    )


def test_log_spread_features_rejects_invalid_inputs(
    make_synthetic_ohlcv: Callable[..., pd.DataFrame],
) -> None:
    """Verify input validation catches missing columns, empty frames, and bad values."""
    df = make_synthetic_ohlcv(n_hours=20, seed=7, include_features=False)

    with pytest.raises(ValueError, match="Missing required OHLCV columns"):
        compute_log_spread_features(df.drop(columns=["volume"]))

    with pytest.raises(ValueError, match="empty"):
        compute_log_spread_features(df.iloc[0:0])

    bad_price = df.copy()
    bad_price.iloc[3, bad_price.columns.get_loc("close")] = 0.0
    with pytest.raises(ValueError, match="strictly positive"):
        compute_log_spread_features(bad_price)

    bad_volume = df.copy()
    bad_volume.iloc[2, bad_volume.columns.get_loc("volume")] = -1.0
    with pytest.raises(ValueError, match="non-negative"):
        compute_log_spread_features(bad_volume)


def test_causal_observation_normalizer_clip_zero_std_and_roundtrip() -> None:
    """Verify train-only fitting, [-5, 5] clipping, zero-std safety, and roundtrip."""
    rng = np.random.default_rng(42)
    train_arr = np.column_stack(
        [
            rng.normal(10.0, 2.0, size=120),
            rng.normal(-3.0, 0.5, size=120),
            np.full(120, 42.0),  # Exact zero std
            np.full(120, 1.0) + rng.normal(0.0, 1e-12, size=120),  # Below eps
        ]
    )

    normalizer = CausalObservationNormalizer(clip=5.0, eps=1e-8)
    assert not normalizer.is_fitted
    with pytest.raises(RuntimeError, match="fitted before transform"):
        normalizer.transform(train_arr[0])
    with pytest.raises(RuntimeError, match="unfitted"):
        normalizer.to_dict()

    normalizer.fit(train_arr)
    assert normalizer.is_fitted
    assert normalizer.mean_ is not None
    assert normalizer.std_ is not None
    assert normalizer.std_[2] == pytest.approx(1.0)
    assert normalizer.std_[3] == pytest.approx(1.0)

    # Transform 1D and 2D probes including extreme outliers and drifted constant col.
    probe_2d = np.array(
        [
            [1e6, -1e6, 42.0, 1.0],
            [normalizer.mean_[0] + normalizer.std_[0], normalizer.mean_[1], 42.5, 1.25],
        ],
        dtype=np.float64,
    )
    transformed = normalizer.transform(probe_2d)
    assert transformed.dtype == np.float32
    assert transformed.shape == probe_2d.shape
    assert np.isfinite(transformed).all()
    assert float(transformed.min()) >= -5.0
    assert float(transformed.max()) <= 5.0
    assert transformed[0, 0] == pytest.approx(5.0)
    assert transformed[0, 1] == pytest.approx(-5.0)
    assert transformed[0, 2] == pytest.approx(0.0)
    assert transformed[1, 0] == pytest.approx(1.0, abs=1e-5)
    assert transformed[1, 1] == pytest.approx(0.0, abs=1e-5)
    assert transformed[1, 2] == pytest.approx(0.5, abs=1e-5)
    assert transformed[1, 3] == pytest.approx(0.25, abs=1e-5)

    transformed_1d = normalizer.transform(probe_2d[1])
    assert transformed_1d.shape == (4,)
    np.testing.assert_array_equal(transformed_1d, transformed[1])

    # Exact JSON-safe roundtrip via to_dict / from_dict.
    payload = json.loads(json.dumps(normalizer.to_dict()))
    restored = CausalObservationNormalizer.from_dict(payload)
    assert restored.clip == normalizer.clip
    assert restored.eps == normalizer.eps
    assert restored.mean_ is not None
    assert restored.std_ is not None
    np.testing.assert_array_equal(restored.mean_, normalizer.mean_)
    np.testing.assert_array_equal(restored.std_, normalizer.std_)
    np.testing.assert_array_equal(restored.transform(probe_2d), transformed)


# ---------------------------------------------------------------------------
# 2. Statistical Rigor (src.rl_trading.stats)
# ---------------------------------------------------------------------------


def test_risk_ratios_analytical_and_zero_volatility() -> None:
    """Verify Sharpe, Sortino, max drawdown, and Calmar on known equity curves."""
    valuations = np.array([100.0, 120.0, 90.0, 108.0, 135.0], dtype=np.float64)
    returns = np.diff(valuations) / valuations[:-1]

    expected_mdd = 1.0 - 90.0 / 120.0
    expected_sharpe = float(np.mean(returns) / np.std(returns, ddof=1) * math.sqrt(252))
    downside_dev = float(np.sqrt(np.mean(np.minimum(returns, 0.0) ** 2)))
    expected_sortino = float(np.mean(returns) / downside_dev * math.sqrt(252))
    expected_calmar = (135.0 / 100.0 - 1.0) / expected_mdd

    assert max_drawdown(valuations) == pytest.approx(expected_mdd)
    assert annualized_sharpe(returns, periods_per_year=252) == pytest.approx(
        expected_sharpe
    )
    assert annualized_sortino(returns, periods_per_year=252) == pytest.approx(
        expected_sortino
    )
    assert calmar_ratio(valuations, periods_per_year=4) == pytest.approx(
        expected_calmar
    )

    # Constant zero-volatility Cash curve returns NaN for undefined ratios.
    const_curve = np.full(30, 1000.0, dtype=np.float64)
    zero_returns = np.zeros(29, dtype=np.float64)
    assert math.isnan(annualized_sharpe(zero_returns))
    assert math.isnan(annualized_sortino(zero_returns))
    assert max_drawdown(const_curve) == pytest.approx(0.0)
    assert math.isnan(calmar_ratio(const_curve))

    # Strictly positive returns have finite Sharpe but NaN Sortino & Calmar.
    up_curve = np.array([100.0, 101.0, 103.0, 106.0, 110.0], dtype=np.float64)
    up_returns = np.diff(up_curve) / up_curve[:-1]
    assert math.isfinite(annualized_sharpe(up_returns))
    assert math.isnan(annualized_sortino(up_returns))
    assert max_drawdown(up_curve) == pytest.approx(0.0)
    assert math.isnan(calmar_ratio(up_curve))


def test_paired_wilcoxon_identical_vs_shifted_and_normal_approx() -> None:
    """Verify exact and normal-approximation paired Wilcoxon signed-rank tests."""
    base = np.linspace(1.0, 12.0, 12)
    identical = paired_wilcoxon_test(base, base)
    assert identical["statistic"] == 0.0
    assert identical["n_nonzero"] == 0
    assert identical["p_value"] == pytest.approx(1.0)
    assert identical["method"] == "exact"

    # 12 strictly positive distinct differences -> exact two-sided p = 2 / 2^12.
    shifted = base + np.linspace(0.5, 2.7, 12)
    res_exact = paired_wilcoxon_test(shifted, base)
    assert res_exact["method"] == "exact"
    assert res_exact["w_minus"] == 0.0
    assert res_exact["statistic"] == 0.0
    assert res_exact["w_plus"] == pytest.approx(12 * 13 / 2)
    assert res_exact["p_value"] == pytest.approx(2.0 / (1 << 12))

    # n_nonzero > 20 triggers continuity-corrected normal approximation.
    large_base = np.zeros(25)
    large_shifted = np.linspace(0.1, 2.5, 25)
    res_normal = paired_wilcoxon_test(large_shifted, large_base)
    assert res_normal["method"] == "normal"
    assert res_normal["statistic"] == 0.0
    assert res_normal["p_value"] < 1e-4


def test_block_bootstrap_ci_determinism_and_bracket() -> None:
    """Verify circular block bootstrap CI determinism and estimate bracketing."""
    rng = np.random.default_rng(7)
    innovations = rng.normal(0.02, 0.05, size=120)
    ar1 = np.empty_like(innovations)
    ar1[0] = innovations[0]
    for i in range(1, len(ar1)):
        ar1[i] = 0.5 * ar1[i - 1] + innovations[i]

    ci_a = block_bootstrap_ci(ar1, n_resamples=300, block_size=12, alpha=0.05, seed=42)
    ci_b = block_bootstrap_ci(ar1, n_resamples=300, block_size=12, alpha=0.05, seed=42)
    ci_c = block_bootstrap_ci(ar1, n_resamples=300, block_size=12, alpha=0.05, seed=99)

    assert ci_a == ci_b
    assert ci_a["ci_low"] <= ci_a["estimate"] <= ci_a["ci_high"]
    assert ci_a["std_error"] > 0.0
    assert ci_a["block_size"] == 12
    assert ci_a["n_resamples"] == 300
    assert (ci_a["ci_low"], ci_a["ci_high"]) != (ci_c["ci_low"], ci_c["ci_high"])

    ci_med = block_bootstrap_ci(
        ar1, n_resamples=200, block_size=12, seed=42, stat_fn=np.median
    )
    assert ci_med["ci_low"] <= ci_med["estimate"] <= ci_med["ci_high"]


def test_holm_bonferroni_monotonicity_and_bounds() -> None:
    """Verify Holm-Bonferroni preserves input order, bounds, and step-down order."""
    assert holm_bonferroni([]) == []

    raw = [0.04, 0.005, 0.02, 0.80]
    adjusted = holm_bonferroni(raw)
    assert adjusted == pytest.approx([0.08, 0.02, 0.06, 0.80])
    assert all(0.0 <= p <= 1.0 for p in adjusted)
    assert all(adj >= r for adj, r in zip(adjusted, raw, strict=True))

    # Step-down cummax enforcement when raw[1] * 2 < raw[0] * 3.
    step_raw = [0.01, 0.012, 0.05, 0.90]
    step_adj = holm_bonferroni(step_raw)
    assert step_adj == pytest.approx([0.04, 0.04, 0.10, 0.90])
    assert step_adj == sorted(step_adj)


def test_deflated_sharpe_ratio_bounds_and_trials_monotonicity() -> None:
    """Verify DSR stays in [0, 1] and decreases as multiple-testing trials grow."""
    trials = (1, 5, 20, 100, 500)
    dsr_values = [
        deflated_sharpe_ratio(sharpe=0.08, n_obs=743, n_trials=n) for n in trials
    ]
    assert all(0.0 <= val <= 1.0 for val in dsr_values)
    assert all(earlier > later for earlier, later in itertools.pairwise(dsr_values))

    # Negative skewness & fat tails widen Sharpe sampling variance, reducing DSR.
    dsr_gauss = deflated_sharpe_ratio(
        sharpe=0.12, n_obs=743, n_trials=10, skew=0.0, kurtosis=3.0
    )
    dsr_fat = deflated_sharpe_ratio(
        sharpe=0.12, n_obs=743, n_trials=10, skew=-1.0, kurtosis=6.0
    )
    assert 0.0 <= dsr_fat < dsr_gauss <= 1.0


# ---------------------------------------------------------------------------
# 3. Realistic Cost Stress-Test (src.rl_trading.stress_test & stress_test_costs)
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("position", "liability_attr"),
    [
        (-1.0, "interest_asset"),  # Short position borrows BTC asset
        (2.0, "interest_fiat"),  # 2x leveraged long borrows USDT fiat
    ],
)
def test_realistic_portfolio_cumulative_borrow_exceeds_gym_overwrite_bug(
    position: float,
    liability_attr: str,
) -> None:
    """Verify cumulative += borrow interest strictly exceeds gym 0.3.5 = overwrite."""
    n_hours = 24
    price = 100.0
    rate = BORROW_INTEREST_RATE

    realistic = RealisticPortfolio.from_target(position, value=1000.0, price=price)
    bugged = RealisticPortfolio.from_target(position, value=1000.0, price=price)

    realistic_drag = sum(
        realistic.update_interest(rate, price, cumulative=True) for _ in range(n_hours)
    )
    bugged_drag = sum(
        bugged.update_interest(rate, price, cumulative=False) for _ in range(n_hours)
    )

    assert realistic_drag > bugged_drag > 0.0
    assert realistic_drag / bugged_drag == pytest.approx(float(n_hours), rel=1e-9)
    assert getattr(realistic, liability_attr) / getattr(
        bugged, liability_attr
    ) == pytest.approx(float(n_hours), rel=1e-9)
    assert realistic.valorisation(price) < bugged.valorisation(price)

    # Also verify via full trajectory replay.
    prices = np.full(n_hours, price, dtype=np.float64)
    targets = np.full(n_hours, position, dtype=np.float64)
    res_cum = replay_trajectory(
        prices,
        prices,
        targets,
        StressScenario(
            name="cum",
            fee_bps=0.0,
            cumulative_borrow_interest=True,
            borrow_interest_rate=rate,
        ),
        initial_position=position,
    )
    res_bug = replay_trajectory(
        prices,
        prices,
        targets,
        StressScenario(
            name="bug",
            fee_bps=0.0,
            cumulative_borrow_interest=False,
            borrow_interest_rate=rate,
        ),
        initial_position=position,
    )
    assert res_cum["total_interest_cost"] > res_bug["total_interest_cost"] > 0.0
    assert res_cum["final_value"] < res_bug["final_value"]


def test_stress_test_history_fee_tiers_monotonically_reduce_return() -> None:
    """Verify active-turnover net return strictly decreases across 1/5/10 bps tiers."""
    history = _build_active_history(n_steps=48, runs=("run_a",))
    scenarios = default_stress_scenarios(
        fee_tiers_bps=(1.0, 5.0, 10.0),
        funding_rate_8h=0.0,
        include_gym_baseline=False,
    )
    results = stress_test_history(history, scenarios=scenarios)
    assert list(results["fee_bps"]) == [1.0, 5.0, 10.0]

    returns = results["portfolio_return"].to_numpy(dtype=float)
    commissions = results["total_commission"].to_numpy(dtype=float)
    assert returns[0] > returns[1] > returns[2]
    assert commissions[0] < commissions[1] < commissions[2]

    summary = summarize_stress_results(results)
    assert len(summary) == 3
    assert list(summary["fee_bps"]) == [1.0, 5.0, 10.0]


def test_stress_test_costs_cli_writes_outputs_to_tmp_path(tmp_path: Path) -> None:
    """Verify src.stress_test_costs CLI replays synthetic history cleanly into tmp."""
    hist_csv = tmp_path / "synthetic_history.csv"
    _build_active_history(n_steps=32, runs=("run_1", "run_2")).to_csv(
        hist_csv, index=False
    )
    out_dir = tmp_path / "stress_out"

    summary_df = stress_test_costs.main(
        [
            "--history",
            str(hist_csv),
            "--fee-tiers",
            "1,5,10",
            "--output-dir",
            str(out_dir),
        ]
    )

    runs_path = out_dir / "stress_test_runs.csv"
    summary_path = out_dir / "stress_test_summary.csv"
    assert runs_path.is_file()
    assert summary_path.is_file()

    runs_df = pd.read_csv(runs_path)
    saved_summary = pd.read_csv(summary_path)
    assert len(runs_df) == 2 * 4  # 2 runs x (gym baseline + 3 realistic tiers)
    assert len(saved_summary) == 4
    assert len(summary_df) == 4

    realistic = saved_summary.loc[saved_summary["cumulative_borrow"]]
    mean_returns = realistic.sort_values("fee_bps")["mean_return"].to_numpy(dtype=float)
    assert mean_returns[0] > mean_returns[1] > mean_returns[2]


# ---------------------------------------------------------------------------
# 4. Opt-in RL V2 Features (DQN, PER, baselines, train, trading_env, validation)
# ---------------------------------------------------------------------------


def test_bootstrap_on_truncation_buffer_done_flags(
    make_synthetic_ohlcv: Callable[..., pd.DataFrame],
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    """Verify --bootstrap-on-truncation stores done=0 on truncation and 1 on ruin."""
    monkeypatch.setattr(train, "LEARNING_STARTS", 4)
    short_frame = make_synthetic_ohlcv(n_hours=12, seed=42, include_features=True)

    def _run_truncation_case(bootstrap: bool) -> np.ndarray:
        argv = [
            "--run-id",
            f"trunc_{bootstrap}",
            "--steps",
            "15",
            "--batch-size",
            "8",
            "--buffer-size",
            "32",
            "--hidden-size",
            "16",
            "--train-freq",
            "4",
        ]
        if bootstrap:
            argv.append("--bootstrap-on-truncation")
        args = train.build_parser().parse_args(argv)
        plan = train.validate_args(args, final_training=False)
        env = trading_env._make_env(short_frame)
        agent = DQNAgent(
            state_size=env.observation_space.shape[0],
            n_actions=env.action_space.n,
            hidden_size=16,
            batch_size=8,
            buffer_size=32,
            seed=42,
        )
        out = tmp_path / f"trunc_{bootstrap}"
        out.mkdir(parents=True, exist_ok=True)
        try:
            train.train_loop(
                args,
                env,
                agent,
                plan,
                output=out,
                model_dir=out,
                final_training=False,
            )
        finally:
            env.close()
        return agent.buffer.dones[: agent.buffer.size].copy()

    default_dones = _run_truncation_case(bootstrap=False)
    bootstrap_dones = _run_truncation_case(bootstrap=True)

    # 12-row TradingEnv truncates on step 11 (buffer index 10).
    assert default_dones[10] == pytest.approx(1.0)
    assert float(default_dones.sum()) == pytest.approx(1.0)
    assert bootstrap_dones[10] == pytest.approx(0.0)
    assert float(bootstrap_dones.sum()) == pytest.approx(0.0)

    # Genuine terminal states (liquidation) MUST still store done=1.0.
    monkeypatch.setattr(train, "LEARNING_STARTS", 2)
    args_term = train.build_parser().parse_args(
        [
            "--run-id",
            "term_check",
            "--steps",
            "5",
            "--batch-size",
            "2",
            "--buffer-size",
            "16",
            "--hidden-size",
            "16",
            "--train-freq",
            "2",
            "--bootstrap-on-truncation",
        ]
    )
    plan_term = train.validate_args(args_term, final_training=False)
    stub_env = _LiquidationStubEnv(state_size=7, n_actions=5)
    stub_agent = DQNAgent(
        state_size=7, n_actions=5, hidden_size=16, batch_size=2, buffer_size=16, seed=42
    )
    term_out = tmp_path / "term_check"
    term_out.mkdir(parents=True, exist_ok=True)
    train.train_loop(
        args_term,
        stub_env,
        stub_agent,
        plan_term,
        output=term_out,
        model_dir=term_out,
        final_training=False,
    )
    term_dones = stub_agent.buffer.dones[: stub_agent.buffer.size]
    assert term_dones[2] == pytest.approx(1.0)
    assert float(term_dones.sum()) == pytest.approx(1.0)


def test_qnetwork_layer_norm_and_dqn_huber_grad_clip() -> None:
    """Verify QNetwork(use_layer_norm=True) gradients and DQNAgent Huber + grad clip."""
    plain_net = QNetwork(
        state_size=7, n_actions=5, hidden_size=32, use_layer_norm=False
    )
    ln_net = QNetwork(state_size=7, n_actions=5, hidden_size=32, use_layer_norm=True)

    assert sum(isinstance(m, nn.LayerNorm) for m in plain_net.network) == 0
    assert sum(isinstance(m, nn.LayerNorm) for m in ln_net.network) == 2

    batch = torch.randn(8, 7, dtype=torch.float32)
    out = ln_net(batch)
    assert out.shape == (8, 5)
    assert torch.isfinite(out).all()
    out.pow(2).mean().backward()
    for param in ln_net.parameters():
        assert param.grad is not None
        assert torch.isfinite(param.grad).all()

    unclipped = DQNAgent(
        state_size=7,
        n_actions=5,
        hidden_size=32,
        batch_size=8,
        buffer_size=32,
        seed=42,
        loss_type="huber",
        huber_delta=1.0,
        grad_clip=None,
        use_layer_norm=True,
    )
    clipped = DQNAgent(
        state_size=7,
        n_actions=5,
        hidden_size=32,
        batch_size=8,
        buffer_size=32,
        seed=42,
        loss_type="huber",
        huber_delta=1.0,
        grad_clip=1.0,
        use_layer_norm=True,
    )
    assert isinstance(clipped.loss_fn, nn.HuberLoss)

    _populate_large_reward_transitions(unclipped.buffer)
    _populate_large_reward_transitions(clipped.buffer)

    loss_unclipped = unclipped.train_step()
    loss_clipped = clipped.train_step()
    assert loss_unclipped is not None
    assert math.isfinite(loss_unclipped)
    assert loss_clipped is not None
    assert math.isfinite(loss_clipped)
    assert loss_clipped == pytest.approx(loss_unclipped, rel=1e-6)

    raw_norm = _grad_l2_norm(unclipped.q_network)
    clipped_norm = _grad_l2_norm(clipped.q_network)
    assert raw_norm > 1.0
    assert clipped_norm <= 1.0 + 1e-5
    assert clipped.updates == 1


def test_per_v2_stratified_batch_is_norm_and_dynamic_max_priority() -> None:
    """Verify PER stratified draws, batch IS weight scaling, and dynamic max."""
    buf = PrioritizedReplayBuffer(
        capacity=16,
        state_size=4,
        seed=11,
        alpha=0.6,
        stratified=True,
        is_norm="batch",
        dynamic_max_priority=True,
    )
    for i in range(16):
        state = np.full(4, float(i), dtype=np.float32)
        buf.add(state, i % 5, 0.0, state, False)

    # With equal leaf masses, stratified sampling across 16 bins hits all 16 leaves.
    *_, indices_uniform, weights_uniform = buf.sample(batch_size=16, beta=0.5)
    assert set(indices_uniform.tolist()) == set(range(16))
    assert weights_uniform.max() == pytest.approx(1.0)

    # Diverse priorities with a tiny outlier: batch IS norm still peaks at 1.0,
    # whereas global IS norm suffers weight collapse when the outlier is unsampled.
    td_errors = np.linspace(0.1, 5.0, 16)
    td_errors[0] = 1e-6
    buf.update_priorities(np.arange(16), td_errors)
    *_, weights_batch = buf.sample(batch_size=8, beta=0.6)
    assert float(weights_batch.max()) == pytest.approx(1.0)
    assert float(weights_batch.min()) > 0.0
    assert np.isfinite(weights_batch).all()

    global_buf = PrioritizedReplayBuffer(
        capacity=16,
        state_size=4,
        seed=11,
        alpha=0.6,
        stratified=True,
        is_norm="global",
    )
    for i in range(16):
        state = np.full(4, float(i), dtype=np.float32)
        global_buf.add(state, i % 5, 0.0, state, False)
    global_buf.update_priorities(np.arange(16), td_errors)
    *_, global_indices, weights_global = global_buf.sample(batch_size=8, beta=0.6)
    if 0 not in global_indices:
        assert float(weights_global.max()) < 0.1

    # Dynamic max priority shrinks to track active leaves, unlike sticky default.
    dyn = PrioritizedReplayBuffer(
        capacity=8, state_size=4, seed=3, dynamic_max_priority=True
    )
    sticky = PrioritizedReplayBuffer(
        capacity=8, state_size=4, seed=3, dynamic_max_priority=False
    )
    for i in range(4):
        s = np.full(4, float(i), dtype=np.float32)
        dyn.add(s, 0, 0.0, s, False)
        sticky.add(s, 0, 0.0, s, False)

    small_td = np.full(4, 0.05)
    dyn.update_priorities([0, 1, 2, 3], small_td)
    sticky.update_priorities([0, 1, 2, 3], small_td)

    expected_active_max = 0.05 + dyn.epsilon
    assert dyn.max_priority == pytest.approx(expected_active_max)
    assert sticky.max_priority == pytest.approx(1.0)

    # New insertion in dynamic mode inherits active max, not sticky 1.0.
    s_new = np.ones(4, dtype=np.float32)
    dyn.add(s_new, 0, 0.0, s_new, False)
    assert dyn.maxs[dyn.leaf + 4] == pytest.approx(expected_active_max)


def test_prioritized_ddqn_no_throwaway_buffer_and_huber_grad_clip(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Verify PrioritizedDoubleDQNAgent avoids throwaway ReplayBuffer and trains."""
    allocated_types: list[type[ReplayBuffer]] = []
    original_init = ReplayBuffer.__init__

    def _tracking_init(
        self: ReplayBuffer, capacity: int, state_size: int, seed: int
    ) -> None:
        allocated_types.append(type(self))
        original_init(self, capacity, state_size, seed)

    monkeypatch.setattr(ReplayBuffer, "__init__", _tracking_init)

    agent = PrioritizedDoubleDQNAgent(
        state_size=7,
        n_actions=5,
        hidden_size=32,
        batch_size=8,
        buffer_size=32,
        seed=42,
        loss_type="huber",
        grad_clip=1.0,
        use_layer_norm=True,
        per_stratified=True,
        per_is_norm="batch",
        per_dynamic_max_priority=True,
    )
    assert allocated_types == [PrioritizedReplayBuffer]

    _populate_large_reward_transitions(agent.buffer)
    loss = agent.train_step()
    assert loss is not None
    assert math.isfinite(loss)
    assert agent.updates == 1
    assert _grad_l2_norm(agent.q_network) <= 1.0 + 1e-5
    assert agent.buffer.max_priority == pytest.approx(float(agent.buffer.maxs[1]))


@pytest.mark.parametrize(
    "positions",
    [
        None,
        [-1.0, 0.0, 1.0],
        [-1.0, -0.5, 0.0, 0.5, 1.0],
    ],
)
def test_causal_quant_baselines_valid_actions_default_and_custom_positions(
    positions: list[float] | None,
) -> None:
    """Verify EMACrossoverAgent and MomentumSignAgent actions across position sets."""
    active = list(POSITIONS if positions is None else positions)
    valid_range = range(len(active))
    long_idx = active.index(1.0)
    short_idx = active.index(-1.0)
    cash_idx = active.index(0.0)

    ema = EMACrossoverAgent(fast_span=3, slow_span=8, positions=positions)
    flat_obs = np.zeros(7, dtype=np.float32)
    up_obs = np.array([0.02, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0], dtype=np.float32)
    down_obs = np.array([-0.03, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0], dtype=np.float32)

    assert ema.choose_action_eval(flat_obs) == cash_idx
    up_actions = [ema.choose_action_eval(up_obs) for _ in range(10)]
    down_actions = [ema.choose_action_eval(down_obs) for _ in range(20)]
    assert all(
        isinstance(a, int) and a in valid_range for a in up_actions + down_actions
    )
    assert up_actions[-1] == long_idx
    assert down_actions[-1] == short_idx

    ema.reset()
    replay_up = [ema.choose_action_eval(up_obs) for _ in range(10)]
    assert replay_up == up_actions

    # MomentumSignAgent: rolling return mode + dead-zone threshold.
    mom = MomentumSignAgent(lookback=4, threshold=0.01, positions=positions)
    tiny_obs = np.array([0.001, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0], dtype=np.float32)
    assert mom.choose_action_eval(tiny_obs) == cash_idx
    mom_up = [mom.choose_action_eval(up_obs) for _ in range(5)]
    mom_down = [mom.choose_action_eval(down_obs) for _ in range(5)]
    assert all(isinstance(a, int) and a in valid_range for a in mom_up + mom_down)
    assert mom_up[-1] == long_idx
    assert mom_down[-1] == short_idx

    mom.reset()
    assert [mom.choose_action_eval(up_obs) for _ in range(5)] == mom_up

    # MomentumSignAgent: precomputed causal feature index mode + NaN safety.
    mom_feat = MomentumSignAgent(
        lookback=4, threshold=0.01, positions=positions, momentum_index=5
    )
    obs_pos = np.array([0.0, 0.0, 0.0, 0.0, 0.0, 0.05, 0.0], dtype=np.float32)
    obs_neg = np.array([0.0, 0.0, 0.0, 0.0, 0.0, -0.05, 0.0], dtype=np.float32)
    obs_nan = np.array([0.0, 0.0, 0.0, 0.0, 0.0, np.nan, 0.0], dtype=np.float32)
    assert mom_feat.choose_action_eval(obs_pos) == long_idx
    assert mom_feat.choose_action_eval(obs_neg) == short_idx
    assert mom_feat.choose_action_eval(obs_nan) == cash_idx


@pytest.mark.parametrize(
    "flag_args",
    [
        ["--bootstrap-on-truncation"],
        ["--loss", "huber"],
        ["--huber-delta", "0.5"],
        ["--grad-clip", "1.0"],
        ["--layer-norm"],
        ["--initial-position", "random"],
        ["--reward-mode", "risk_adjusted"],
        ["--reward-scale", "2.0"],
        ["--ruin-penalty", "1.0"],
        ["--per-stratified"],
        ["--per-is-norm", "batch"],
        ["--per-dynamic-max-priority"],
        ["--per-epsilon", "0.0001"],
        ["--normalize-obs"],
        ["--eval-freq", "500"],
        ["--deterministic-cuda"],
        ["--feature-set", "normalized"],
    ],
)
def test_final_training_rejects_every_v2_flag(
    tmp_path: Path,
    flag_args: list[str],
) -> None:
    """Verify final_training=True blocks every opt-in V2 flag before touching disk."""
    blocked_dir = tmp_path / "blocked_final"
    with pytest.raises(ValueError, match="Final training requires"):
        train.main(
            [
                "--run-id",
                "final_v2_guard",
                "--output-dir",
                str(blocked_dir),
                *flag_args,
            ],
            final_training=True,
        )
    assert not blocked_dir.exists()


def test_train_build_config_omits_default_v2_keys_and_records_opt_in() -> None:
    """Verify config.json stays backward-compatible when V2 flags stay at defaults."""
    default_args = train.build_parser().parse_args(["--run-id", "default_cfg"])
    default_plan = train.validate_args(default_args, final_training=False)
    default_cfg = train.build_config(default_args, default_plan, final_training=False)

    for v2_key in (
        "bootstrap_on_truncation",
        "loss",
        "huber_delta",
        "grad_clip",
        "layer_norm",
        "initial_position",
        "reward_mode",
        "reward_scale",
        "ruin_penalty",
        "normalize_obs",
        "eval_freq",
        "deterministic_cuda",
    ):
        assert v2_key not in default_cfg

    v2_args = train.build_parser().parse_args(
        [
            "--run-id",
            "v2_cfg",
            "--algorithm",
            "ddqn",
            "--replay",
            "per",
            "--bootstrap-on-truncation",
            "--loss",
            "huber",
            "--grad-clip",
            "1.0",
            "--layer-norm",
            "--normalize-obs",
            "--per-stratified",
            "--per-is-norm",
            "batch",
            "--per-dynamic-max-priority",
        ]
    )
    v2_plan = train.validate_args(v2_args, final_training=False)
    v2_cfg = train.build_config(v2_args, v2_plan, final_training=False)
    assert v2_cfg["bootstrap_on_truncation"] is True
    assert v2_cfg["loss"] == "huber"
    assert v2_cfg["grad_clip"] == pytest.approx(1.0)
    assert v2_cfg["layer_norm"] is True
    assert v2_cfg["normalize_obs"] is True
    assert v2_cfg["per_stratified"] is True
    assert v2_cfg["per_is_norm"] == "batch"
    assert v2_cfg["per_dynamic_max_priority"] is True


def test_trading_env_v2_options_offline(
    monkeypatch: pytest.MonkeyPatch,
    synthetic_processed_dir: Path,
) -> None:
    """Verify V2 normalized features, causal normalizer, and risk-adjusted rewards."""
    monkeypatch.setattr(trading_env, "DATA", synthetic_processed_dir)
    env = trading_env.make_env(
        "train",
        feature_set="normalized",
        window="V4",
        initial_position="random",
        reward_mode="risk_adjusted",
        ruin_penalty=1.0,
        normalize_obs=True,
    )
    try:
        obs, _ = env.reset(seed=42)
        assert env.observation_space.shape == (9,)
        assert np.isfinite(obs).all()
        assert hasattr(env.unwrapped, "observation_normalizer")
        assert isinstance(
            env.unwrapped.observation_normalizer, CausalObservationNormalizer
        )
    finally:
        env.close()

    # Risk-adjusted reward penalizes negative log-returns 1.5x vs 1.0x for gains.
    risk_fn = trading_env._build_reward_function("risk_adjusted", 1.0)
    gain = risk_fn(
        {("portfolio_valuation", -2): 100.0, ("portfolio_valuation", -1): 110.0}
    )
    loss = risk_fn(
        {("portfolio_valuation", -2): 110.0, ("portfolio_valuation", -1): 100.0}
    )
    assert gain == pytest.approx(math.log(1.1))
    assert loss == pytest.approx(-1.5 * math.log(1.1))

    # _RuinPenaltyWrapper subtracts ruin_penalty exclusively on terminated=True.
    wrapped = trading_env._RuinPenaltyWrapper(_LiquidationStubEnv(), ruin_penalty=2.5)
    wrapped.reset(seed=42)
    _, r1, term1, _, _ = wrapped.step(0)
    _, r2, term2, _, _ = wrapped.step(0)
    _, r3, term3, _, _ = wrapped.step(0)
    assert (term1, term2, term3) == (False, False, True)
    assert r1 == pytest.approx(-0.1)
    assert r2 == pytest.approx(-0.1)
    assert r3 == pytest.approx(-2.6)


def test_validation_returns_exact_return_and_risk_metrics_preserving_keys(
    monkeypatch: pytest.MonkeyPatch,
    synthetic_processed_dir: Path,
) -> None:
    """Verify evaluate_validation adds exact return and risk ratios cleanly."""
    monkeypatch.setattr(trading_env, "DATA", synthetic_processed_dir)

    historical_keys = {
        "portfolio_return",
        "market_return",
        "excess_return",
        "steps",
        "total_reward",
        "action_changes",
        "terminated",
        "truncated",
        "action_0_count",
        "action_1_count",
        "action_2_count",
        "action_3_count",
        "action_4_count",
    }
    v2_keys = {
        "exact_portfolio_return",
        "annualized_sharpe",
        "annualized_sortino",
        "max_drawdown",
        "calmar_ratio",
        "notional_turnover",
    }

    active = validation.evaluate_validation(
        EMACrossoverAgent(fast_span=12, slow_span=48),
        seed=42,
        window="V4",
    )
    assert historical_keys.issubset(active.keys())
    assert v2_keys.issubset(active.keys())
    assert isinstance(active["exact_portfolio_return"], float)
    assert abs(active["exact_portfolio_return"] - active["portfolio_return"]) <= 5.1e-5
    assert math.isfinite(active["annualized_sharpe"])
    assert math.isfinite(active["annualized_sortino"])
    assert math.isfinite(active["calmar_ratio"])
    assert 0.0 <= active["max_drawdown"] <= 1.0
    assert active["notional_turnover"] > 0.0

    cash = validation.evaluate_validation(CashAgent(), seed=42, window="V4")
    assert cash["exact_portfolio_return"] == pytest.approx(0.0)
    assert cash["notional_turnover"] == pytest.approx(0.0)
    assert cash["max_drawdown"] == pytest.approx(0.0)
    assert math.isnan(cash["annualized_sharpe"])
    assert math.isnan(cash["annualized_sortino"])
    assert math.isnan(cash["calmar_ratio"])

    # Also verify normalized feature_set + causal observation normalization path.
    norm_res = validation.evaluate_validation(
        BuyAndHoldAgent(),
        seed=42,
        feature_set="normalized",
        window="V4",
        normalize_obs=True,
    )
    assert norm_res["steps"] == active["steps"]
    assert math.isfinite(norm_res["exact_portfolio_return"])


# ---------------------------------------------------------------------------
# 5. DRY Analytics & Reproducibility (diagnostics, analyze_v4, analyze_robustness)
# ---------------------------------------------------------------------------


def test_analyze_v4_experiments_regenerates_exact_b0_e7_tables(tmp_path: Path) -> None:
    """Verify B0-E7 regeneration reproduces published comparison table to < 1e-12."""
    out_dir = tmp_path / "v4"
    analyze_v4_experiments.main(["--output-dir", str(out_dir)])

    csv_files = list(out_dir.glob("*.csv"))
    assert len(csv_files) == 28

    filename = "B0_E1_E2_E3_E4_E5_E6_E7_comparison.csv"
    regenerated = pd.read_csv(out_dir / filename)
    published = pd.read_csv(RESULTS / filename)

    assert list(regenerated.columns) == list(published.columns)
    assert regenerated.shape == published.shape == (57, len(published.columns))

    for col in published.columns:
        if pd.api.types.is_numeric_dtype(published[col]):
            diff = np.abs(
                regenerated[col].to_numpy(dtype=np.float64)
                - published[col].to_numpy(dtype=np.float64)
            )
            assert float(diff.max()) < 1e-12, f"Column {col} exceeded 1e-12 tolerance"
        else:
            assert regenerated[col].equals(published[col])


def test_analyze_robustness_runs_without_smoke_directories(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Verify analyze_robustness succeeds by default and skips missing smoke dirs."""
    out_dir = tmp_path / "rob"
    with monkeypatch.context() as mp:
        mp.setattr(
            analyze_robustness,
            "verify_smoke_runs",
            lambda: pytest.fail("Default robustness run should not require smoke dirs"),
        )
        analyze_robustness.main(["--output-dir", str(out_dir)])

    for filename in analyze_robustness.OUTPUT_FILES:
        assert (out_dir / filename).is_file()

    comparison = pd.read_csv(out_dir / "R_comparison.csv")
    baselines = pd.read_csv(out_dir / "R_baselines.csv")
    assert len(comparison) == 60
    assert len(baselines) == 48

    # Even with --check-smoke logic invoked on an empty results root, absent smoke
    # directories must skip cleanly rather than raise FileNotFoundError.
    empty_results = tmp_path / "empty_results"
    empty_results.mkdir()
    monkeypatch.setattr(analyze_robustness, "RESULTS", empty_results)
    analyze_robustness.verify_smoke_runs()


def test_diagnostics_zero_volatility_cash_validation_and_valid_counts() -> None:
    """Verify diagnostics validates zero-vol NaNs and exports n_valid_* counts."""
    cash_values = [1000.0] * 12
    cash_risk = risk_metrics(cash_values)
    assert math.isnan(cash_risk["hourly_sharpe_rf0"])
    assert math.isnan(cash_risk["hourly_sortino_rf0"])
    validate_risk_ratios(cash_values, cash_risk, run_id="R_V3_Cash_seed42")

    # Non-NaN Sharpe on a zero-volatility curve must be rejected.
    with pytest.raises(ValueError, match="Expected NaN Sharpe"):
        validate_risk_ratios(
            cash_values,
            {**cash_risk, "hourly_sharpe_rf0": 0.0},
            run_id="R_V3_BadCash",
        )

    active_values = [1000.0, 1010.0, 995.0, 1020.0, 1005.0, 1030.0]
    active_risk = risk_metrics(active_values)
    validate_risk_ratios(active_values, active_risk, run_id="R_V3_Active_seed42")

    with pytest.raises(ValueError, match="Expected finite Sharpe"):
        validate_risk_ratios(
            active_values,
            {**active_risk, "hourly_sharpe_rf0": float("nan")},
            run_id="R_V3_BadActive",
        )

    # Aggregate mixed active + zero-vol Cash runs and verify n_valid_sharpe/sortino.
    base_row = {col: 0.0 for col in BASE_AGGREGATE_METRICS}
    summary = pd.DataFrame(
        [
            {
                **base_row,
                "experiment": "E9d",
                "window": "V1",
                "hourly_sharpe_rf0": 0.10,
                "hourly_sortino_rf0": 0.20,
            },
            {
                **base_row,
                "experiment": "E9d",
                "window": "V1",
                "hourly_sharpe_rf0": 0.30,
                "hourly_sortino_rf0": 0.40,
            },
            {
                **base_row,
                "experiment": "E9d",
                "window": "V1",
                "hourly_sharpe_rf0": float("nan"),
                "hourly_sortino_rf0": float("nan"),
            },
            {
                **base_row,
                "experiment": "E9d",
                "window": "V2",
                "hourly_sharpe_rf0": float("nan"),
                "hourly_sortino_rf0": float("nan"),
            },
        ]
    )

    overall, by_window = aggregate_diagnostics(summary, BASE_AGGREGATE_METRICS)
    assert int(overall.loc[0, "n_valid_sharpe"]) == 2
    assert int(overall.loc[0, "n_valid_sortino"]) == 2
    assert overall.loc[0, "hourly_sharpe_rf0"] == pytest.approx(0.20)
    assert overall.loc[0, "hourly_sortino_rf0"] == pytest.approx(0.30)

    v1 = by_window.loc[by_window["window"] == "V1"].iloc[0]
    v2 = by_window.loc[by_window["window"] == "V2"].iloc[0]
    assert int(v1["n_valid_sharpe"]) == 2
    assert int(v1["n_valid_sortino"]) == 2
    assert v1["hourly_sharpe_rf0"] == pytest.approx(0.20)
    assert int(v2["n_valid_sharpe"]) == 0
    assert int(v2["n_valid_sortino"]) == 0
    assert math.isnan(float(v2["hourly_sharpe_rf0"]))
    assert math.isnan(float(v2["hourly_sortino_rf0"]))

"""Unified transaction-level financial diagnostics engine for DDQN studies.

Replays trained validation checkpoints hour-by-hour through ``gym-trading-env``,
reconciles every step against exact portfolio accounting (holding P&L, trading
commissions, and borrow-interest effects), verifies protected artifact SHA-256
digests, validates finite vs. zero-denominator NaN risk ratios, and publishes
four diagnostic CSV tables atomically.
"""

from __future__ import annotations

import argparse
import json
import logging
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from importlib.metadata import version
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import torch
from gym_trading_env.utils.portfolio import TargetPortfolio

from src.agents.dqn import DoubleDQNAgent
from src.analyze_costs import account_step, reconcile
from src.analyze_final import risk_metrics
from src.evaluate_final import FINAL, MODEL_HASH
from src.rl_trading.experiments import (
    MODELS,
    RESULTS,
    ROOT,
    STATE_SIZE_BASE,
    add_output_args,
    atomic_output_dir,
    check_output_target,
    read_json,
    require,
    require_array_equal,
    snapshot_hashes,
    verify_hashes,
)
from src.trading_env import (
    BORROW_INTEREST_RATE,
    TRADING_FEES,
    make_env,
)

logger = logging.getLogger(__name__)

EXPECTED_ENV_VERSION: str = "0.3.5"
INITIAL_PORTFOLIO_VALUE: float = 1000.0
TEACHER_ROUNDING_TOL: float = 0.000050001

BASE_AGGREGATE_METRICS: tuple[str, ...] = (
    "total_return",
    "max_drawdown",
    "hourly_volatility",
    "hourly_sharpe_rf0",
    "hourly_sortino_rf0",
    "commissions",
    "commissions_pct_initial",
    "gross_notional",
    "cumulative_turnover",
    "holding_pnl",
    "net_interest_effect",
    "mean_target_position",
    "mean_absolute_real_position",
    "action_changes",
    "action_change_rate_pct",
)

EXTENDED_AGGREGATE_METRICS: tuple[str, ...] = (
    "total_return",
    "max_drawdown",
    "hourly_volatility",
    "hourly_sharpe_rf0",
    "hourly_sortino_rf0",
    "commissions",
    "commissions_pct_initial",
    "gross_notional",
    "cumulative_turnover",
    "holding_pnl",
    "net_interest_effect",
    "mean_target_position",
    "mean_abs_target_position",
    "mean_absolute_real_position",
    "action_changes",
    "action_change_rate_pct",
)


@dataclass(frozen=True)
class DiagnosticsStudySpec:
    """Declarative specification for replaying and auditing a study's runs.

    Attributes:
        study_label: Study code used in log output (e.g. ``"E8"``, ``"E11"``).
        default_output_dir: Default directory for diagnostic CSV outputs.
        windows: Ordered validation window names (typically ``V1``..``V4``).
        experiments: Ordered experiment identifiers belonging to the study.
        seeds: Ordered training seeds per ``(window, experiment)`` cell.
        run_name_fn: Maps ``(window, experiment, seed)`` to canonical run folder.
        validate_run_fn: Validates source run artifacts and returns metadata dict.
        positions_for_experiment: Returns ordered target positions for an experiment.
        expected_transitions: Expected total hourly rows across all replayed runs.
        include_position_metadata: Attach ``positions`` JSON and ``n_actions`` to
            each transition and run summary row (used by E10/E11).
        include_abs_target_metric: Include ``mean_abs_target_position`` in
            summaries and aggregated tables (used by E10/E11).
        extra_summary_keys: Optional keys copied from ``validate_run_fn`` output
            into each run summary row (e.g. E11 hyperparameter budgets).
    """

    study_label: str
    default_output_dir: Path
    windows: tuple[str, ...]
    experiments: tuple[str, ...]
    seeds: tuple[int, ...]
    run_name_fn: Callable[[str, str, int], str]
    validate_run_fn: Callable[[str, str, int], Mapping[str, Any]]
    positions_for_experiment: Callable[[str], Sequence[float]]
    expected_transitions: int
    include_position_metadata: bool = False
    include_abs_target_metric: bool = False
    extra_summary_keys: tuple[str, ...] = ()

    @property
    def expected_runs(self) -> int:
        """Total number of ``(window, experiment, seed)`` runs in this study."""
        return len(self.windows) * len(self.experiments) * len(self.seeds)

    @property
    def aggregate_metrics(self) -> list[str]:
        """Ordered metric columns averaged in global and per-window summaries."""
        if self.include_abs_target_metric:
            return list(EXTENDED_AGGREGATE_METRICS)
        return list(BASE_AGGREGATE_METRICS)


def load_eval_agent(
    run_id: str,
    seed: int,
    positions: Sequence[float],
) -> DoubleDQNAgent:
    """Load a trained DDQN checkpoint in deterministic CPU evaluation mode.

    Args:
        run_id: Canonical run folder name under ``results/`` and ``models/``.
        seed: Random seed passed to ``DoubleDQNAgent``.
        positions: Discrete target position set defining ``n_actions``.

    Returns:
        Frozen ``DoubleDQNAgent`` with gradients disabled and ``eval()`` set.
    """
    config = read_json(RESULTS / run_id / "config.json")
    checkpoint = MODELS / run_id / "dqn.pt"
    weights = torch.load(checkpoint, map_location="cpu", weights_only=True)

    require(
        all(bool(torch.isfinite(tensor).all().item()) for tensor in weights.values()),
        f"Non-finite weights in checkpoint: {run_id}",
    )

    agent = DoubleDQNAgent(
        state_size=STATE_SIZE_BASE,
        n_actions=len(positions),
        hidden_size=config["hidden_size"],
        lr=config["lr"],
        gamma=config["gamma"],
        batch_size=config["batch_size"],
        buffer_size=config["buffer_size"],
        target_update_freq=config["target_update_freq"],
        seed=seed,
        device="cpu",
    )
    agent.q_network.load_state_dict(weights, strict=True)
    agent.q_network.eval()
    agent.q_network.requires_grad_(False)
    return agent


def validate_risk_ratios(
    values: Sequence[float],
    risk: Mapping[str, float],
    *,
    run_id: str,
) -> None:
    """Validate that Sharpe and Sortino ratios are NaN iff their denominator is zero.

    Zero-volatility runs (such as 100% Cash policies like ``R_V3_E9d_seed44``,
    ``R_V2_E10a_seed42``, and ``E11g/h/k`` flat seeds) mathematically produce
    ``0 / 0`` risk-adjusted ratios. This check guarantees those NaNs are logged
    transparently and never mask non-finite arithmetic bugs.

    Args:
        values: Positive hourly portfolio valuations starting at reset.
        risk: Dictionary returned by ``src.analyze_final.risk_metrics``.
        run_id: Run identifier used in logs and error messages.
    """
    arr = np.asarray(values, dtype=float)
    returns = arr[1:] / arr[:-1] - 1.0
    volatility = float(returns.std(ddof=1))
    downside = float(np.sqrt(np.mean(np.minimum(returns, 0.0) ** 2)))

    sharpe = risk["hourly_sharpe_rf0"]
    sortino = risk["hourly_sortino_rf0"]

    if volatility > 0.0:
        require(
            bool(np.isfinite(sharpe)),
            f"Expected finite Sharpe for positive volatility in {run_id}",
        )
    else:
        require(
            bool(np.isnan(sharpe)),
            f"Expected NaN Sharpe for zero-volatility run {run_id}",
        )
        logger.info(
            "Zero-volatility run %s: hourly_sharpe_rf0 is NaN (denominator=0).",
            run_id,
        )

    if downside > 0.0:
        require(
            bool(np.isfinite(sortino)),
            f"Expected finite Sortino for positive downside deviation in {run_id}",
        )
    else:
        require(
            bool(np.isnan(sortino)),
            f"Expected NaN Sortino for zero-downside run {run_id}",
        )
        logger.info(
            "Zero-downside run %s: hourly_sortino_rf0 is NaN (denominator=0).",
            run_id,
        )


def aggregate_diagnostics(
    summary: pd.DataFrame,
    metrics: Sequence[str],
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Compute global and per-window diagnostic means with valid-ratio counts.

    Explicitly exports ``n_valid_sharpe`` and ``n_valid_sortino`` alongside mean
    metrics so readers can see exact denominators whenever zero-volatility runs
    contribute ``NaN`` to Sharpe or Sortino averages.

    Args:
        summary: Run-level diagnostics DataFrame.
        metrics: Ordered metric column names to average.

    Returns:
        Tuple ``(overall, by_window)`` DataFrames.
    """
    metric_cols = list(metrics)

    def _aggregate_for(keys: list[str]) -> pd.DataFrame:
        means = summary.groupby(keys)[metric_cols].mean().reset_index()
        valid_counts = (
            summary.groupby(keys)
            .agg(
                n_valid_sharpe=("hourly_sharpe_rf0", "count"),
                n_valid_sortino=("hourly_sortino_rf0", "count"),
            )
            .reset_index()
        )
        return means.merge(valid_counts, on=keys, validate="one_to_one")

    return _aggregate_for(["experiment"]), _aggregate_for(["experiment", "window"])


def _replay_episode(
    agent: DoubleDQNAgent,
    env: Any,
    *,
    seed: int,
    positions: Sequence[float],
    metadata: Mapping[str, Any],
    run_id: str,
) -> dict[str, Any]:
    """Step through one validation episode while reconciling every transition."""
    state, info = env.reset(seed=seed)
    env.action_space.seed(seed)

    initial_value = float(info["portfolio_valuation"])
    reconcile(initial_value, INITIAL_PORTFOLIO_VALUE)
    reconcile(info["position"], 0.0)

    old_position = float(info["position"])
    price_before = float(info["data_close"])
    portfolio = TargetPortfolio(
        position=old_position,
        value=initial_value,
        price=price_before,
    )

    values = [initial_value]
    prices = [price_before]
    dates = [pd.to_datetime(info["date"], utc=True)]
    counts = np.zeros(len(positions), dtype=int)
    records: list[dict[str, Any]] = []
    total_reward = 0.0
    action_changes = 0
    terminated = False
    truncated = False

    with torch.inference_mode():
        while not (terminated or truncated):
            action = int(agent.choose_action_eval(state))
            require(
                bool(env.action_space.contains(action)),
                f"Action {action} outside action space: {run_id}",
            )
            new_position = float(positions[action])
            counts[action] += 1
            changed = old_position != new_position
            action_changes += int(changed)
            real_before = float(info["real_position"])

            reconcile(portfolio.valorisation(price_before), values[-1])
            state, reward, terminated, truncated, info = env.step(action)
            price_after = float(info["data_close"])

            cost = account_step(
                portfolio=portfolio,
                old_position=old_position,
                new_position=new_position,
                price_before=price_before,
                price_after=price_after,
                trading_fees=TRADING_FEES,
                borrow_interest_rate=BORROW_INTEREST_RATE,
            )
            actual_value = float(info["portfolio_valuation"])
            reconcile(cost["value_after"], actual_value)
            reconcile(portfolio.real_position(price_after), info["real_position"])
            reconcile(new_position, info["position"])
            reconcile(np.log(actual_value / values[-1]), reward)

            total_reward += float(reward)
            date = pd.to_datetime(info["date"], utc=True)
            require(
                date - dates[-1] == pd.Timedelta(hours=1),
                f"Invalid hourly chronology: {run_id}",
            )

            records.append(
                {
                    **metadata,
                    "step": len(records) + 1,
                    "date_utc": date,
                    "action": action,
                    "target_position": new_position,
                    "real_position_before": real_before,
                    "real_position_after": float(info["real_position"]),
                    "position_changed": changed,
                    "price_before": price_before,
                    "price_after": price_after,
                    "reward": float(reward),
                    **cost,
                }
            )
            values.append(actual_value)
            prices.append(price_after)
            dates.append(date)
            old_position = new_position
            price_before = price_after

    return {
        "frame": pd.DataFrame(records),
        "values": values,
        "prices": prices,
        "counts": counts,
        "total_reward": total_reward,
        "action_changes": action_changes,
        "terminated": terminated,
        "truncated": truncated,
        "initial_value": initial_value,
    }


def _verify_replay_against_history(
    replay: Mapping[str, Any],
    expected: Mapping[str, Any],
    *,
    actual_return: float,
    market_return: float,
    n_actions: int,
    run_id: str,
    recompute: bool,
) -> None:
    """Verify episode replay invariants against published validation metrics.

    In strict mode (``recompute=False``), action trajectories, reward totals,
    and returns must match ``validation.csv`` bit-for-bit within tolerance.
    In ``recompute=True`` mode, deterministic environment invariants (horizon
    and market return) are still enforced while cross-platform policy diffs
    are logged without aborting.
    """
    frame: pd.DataFrame = replay["frame"]
    counts: np.ndarray = replay["counts"]
    action_changes: int = replay["action_changes"]
    total_reward: float = replay["total_reward"]

    require(not replay["terminated"], f"Unexpected episode termination: {run_id}")
    require(replay["truncated"], f"Expected truncation at window end: {run_id}")
    require(
        len(frame) == int(expected["steps"]),
        f"Replay step count mismatch for {run_id}: {len(frame)} != {expected['steps']}",
    )
    reconcile(market_return, float(expected["market_return"]))

    expected_counts = [int(expected[f"action_{i}_count"]) for i in range(n_actions)]
    if not recompute:
        require(
            action_changes == int(expected["action_changes"]),
            f"Action change count mismatch for {run_id}: "
            f"{action_changes} != {expected['action_changes']}",
        )
        require_array_equal(
            counts,
            expected_counts,
            message=f"Action count histogram mismatch for {run_id}",
        )
        reconcile(total_reward, float(expected["total_reward"]))
        reconcile(actual_return, float(expected["portfolio_return"]))
    else:
        return_diff = abs(actual_return - float(expected["portfolio_return"]))
        if return_diff > 1e-8 or not np.array_equal(counts, expected_counts):
            logger.info(
                "Recompute delta on %s: return_diff=%.6f, action_changes=%d (hist=%d)",
                run_id,
                return_diff,
                action_changes,
                int(expected["action_changes"]),
            )


def diagnose_run(
    spec: DiagnosticsStudySpec,
    window: str,
    experiment: str,
    seed: int,
    *,
    recompute: bool = False,
) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Replay and financially audit one ``(window, experiment, seed)`` model.

    Args:
        spec: Study diagnostics specification.
        window: Validation window identifier.
        experiment: Experiment identifier.
        seed: Random seed.
        recompute: When ``True``, tolerate cross-platform float differences from
            historical ``validation.csv`` while enforcing all internal accounting
            and risk-ratio invariants.

    Returns:
        Tuple ``(transaction_frame, run_summary_dict)``.
    """
    validated = spec.validate_run_fn(window, experiment, seed)
    positions = list(spec.positions_for_experiment(experiment))
    run_id = spec.run_name_fn(window, experiment, seed)

    expected = (
        pd.read_csv(RESULTS / run_id / "validation.csv")
        .set_index("agent")
        .loc["DDQN"]
        .to_dict()
    )
    agent = load_eval_agent(run_id, seed, positions)
    env = make_env(
        "validation",
        feature_set="base",
        window=window,
        positions=positions,
    )

    metadata: dict[str, Any] = {
        "window": window,
        "experiment": experiment,
        "seed": seed,
        "run": run_id,
    }
    if spec.include_position_metadata:
        metadata["positions"] = json.dumps(positions)
        metadata["n_actions"] = len(positions)

    try:
        replay = _replay_episode(
            agent,
            env,
            seed=seed,
            positions=positions,
            metadata=metadata,
            run_id=run_id,
        )
        metrics = env.unwrapped.get_metrics()
        actual_return = float(metrics["Portfolio Return"].strip("%")) / 100.0
        market_return = float(metrics["Market Return"].strip("%")) / 100.0

        _verify_replay_against_history(
            replay,
            expected,
            actual_return=actual_return,
            market_return=market_return,
            n_actions=len(positions),
            run_id=run_id,
            recompute=recompute,
        )

        values: list[float] = replay["values"]
        prices: list[float] = replay["prices"]
        frame: pd.DataFrame = replay["frame"]
        counts: np.ndarray = replay["counts"]
        initial_value: float = replay["initial_value"]
        action_changes: int = replay["action_changes"]

        risk = risk_metrics(values)
        market_risk = risk_metrics(prices)
        validate_risk_ratios(values, risk, run_id=run_id)

        require(
            abs(risk["total_return"] - actual_return) <= TEACHER_ROUNDING_TOL,
            f"Return reconciliation failed: {run_id}",
        )
        require(
            abs(market_risk["total_return"] - market_return) <= TEACHER_ROUNDING_TOL,
            f"Market reconciliation failed: {run_id}",
        )

        fees = float(frame["commission"].sum())
        holding = float(frame["holding_pnl"].sum())
        interest = float(frame["interest_effect"].sum())
        net_pnl = values[-1] - initial_value
        reconcile(net_pnl, holding - fees + interest)

        summary: dict[str, Any] = {
            **metadata,
            **risk,
            "market_return": market_return,
            "historical_return": actual_return,
        }
        for key in spec.extra_summary_keys:
            summary[key] = validated[key]
        summary.update(
            {
                "initial_value": initial_value,
                "final_value": values[-1],
                "net_pnl": net_pnl,
                "commissions": fees,
                "commissions_pct_initial": 100.0 * fees / initial_value,
                "gross_notional": float(frame["gross_notional"].sum()),
                "cumulative_turnover": float(frame["turnover"].sum()),
                "holding_pnl": holding,
                "net_interest_effect": interest,
                "mean_target_position": float(frame["target_position"].mean()),
            }
        )
        if spec.include_abs_target_metric:
            summary["mean_abs_target_position"] = float(
                frame["target_position"].abs().mean()
            )
        summary.update(
            {
                "mean_real_position": float(frame["real_position_before"].mean()),
                "mean_absolute_real_position": float(
                    frame["real_position_before"].abs().mean()
                ),
                "action_changes": action_changes,
                "action_change_rate_pct": 100.0 * action_changes / len(frame),
                "max_reconciliation_error": float(
                    frame["reconciliation_error"].abs().max()
                ),
            }
        )
        for i, count in enumerate(counts):
            summary[f"action_{i}_count"] = int(count)
        return frame, summary
    finally:
        env.close()


def collect_protected_paths(spec: DiagnosticsStudySpec) -> list[Path]:
    """Return every frozen official and study artifact guarded by SHA-256."""
    protected: list[Path] = [
        FINAL / "dqn.pt",
        FINAL / "config.json",
        ROOT / "eval" / "evaluation_results.csv",
    ]
    for optional_name in ("evaluation_smoke.csv", "model_sha256.txt", "training.csv"):
        candidate = FINAL / optional_name
        if candidate.is_file():
            protected.append(candidate)

    for window in spec.windows:
        for experiment in spec.experiments:
            for seed in spec.seeds:
                run_id = spec.run_name_fn(window, experiment, seed)
                protected.append(MODELS / run_id / "dqn.pt")
                protected.extend(
                    RESULTS / run_id / filename
                    for filename in ("config.json", "training.csv", "validation.csv")
                )
    return protected


def run_study_diagnostics(
    spec: DiagnosticsStudySpec,
    *,
    output_dir: Path | None = None,
    overwrite: bool = False,
    recompute: bool = False,
) -> Path:
    """Execute full transaction-level diagnostics for a study and publish CSVs.

    Args:
        spec: Declarative specification for the study.
        output_dir: Optional destination directory (defaults to
            ``spec.default_output_dir``).
        overwrite: Allow replacing an existing output directory when ``True``.
        recompute: Relax exact policy match against historical CSVs to allow
            replaying locally retrained checkpoints.

    Returns:
        Path to the published diagnostics directory.
    """
    require(
        version("gym-trading-env") == EXPECTED_ENV_VERSION,
        f"Expected gym-trading-env=={EXPECTED_ENV_VERSION}",
    )
    dest_dir = output_dir or spec.default_output_dir
    check_output_target(dest_dir, overwrite=overwrite)

    torch.set_num_threads(1)

    protected = collect_protected_paths(spec)
    hashes = snapshot_hashes(protected)
    require(
        hashes[FINAL / "dqn.pt"] == MODEL_HASH,
        "Unexpected official model SHA-256 hash",
    )

    traces: list[pd.DataFrame] = []
    summaries: list[dict[str, Any]] = []
    total_runs = spec.expected_runs

    for window in spec.windows:
        for experiment in spec.experiments:
            for seed in spec.seeds:
                trace, run_summary = diagnose_run(
                    spec,
                    window,
                    experiment,
                    seed,
                    recompute=recompute,
                )
                traces.append(trace)
                summaries.append(run_summary)
                print(
                    f"OK {run_summary['run']} "
                    f"| Return {run_summary['total_return']:.4%} "
                    f"| Fees {run_summary['commissions']:.4f} "
                    f"| {len(summaries)}/{total_runs}",
                    flush=True,
                )

    transactions = pd.concat(traces, ignore_index=True)
    summary = pd.DataFrame(summaries)

    require(
        len(summary) == total_runs,
        f"Expected {total_runs} summarized runs, got {len(summary)}",
    )
    require(
        len(transactions) == spec.expected_transitions,
        f"Expected {spec.expected_transitions} transitions, got {len(transactions)}",
    )
    require(
        not bool(summary.duplicated(["window", "experiment", "seed"]).any()),
        "Duplicate (window, experiment, seed) rows in diagnostics summary",
    )
    require(
        bool(
            np.isfinite(transactions.select_dtypes(include="number").to_numpy()).all()
        ),
        "Non-finite numeric value detected in transaction history",
    )

    overall, by_window = aggregate_diagnostics(summary, spec.aggregate_metrics)
    verify_hashes(hashes)

    with atomic_output_dir(dest_dir, overwrite=overwrite) as staging:
        transactions.to_csv(staging / "transaction_history.csv", index=False)
        summary.to_csv(staging / "run_summary.csv", index=False)
        by_window.to_csv(staging / "summary_by_window.csv", index=False)
        overall.to_csv(staging / "summary_global.csv", index=False)

    print("\n===== GLOBAL DIAGNOSTICS =====")
    print(overall.to_string(index=False))
    print("\nTransitions:", len(transactions))
    print("Models checked:", len(summary))
    print(f"{spec.study_label} DIAGNOSTICS OK")
    print("PROTECTED ARTIFACTS UNCHANGED")
    return dest_dir


def run_diagnostics_cli(
    spec: DiagnosticsStudySpec,
    description: str,
    argv: Sequence[str] | None = None,
) -> Path:
    """Parse standard CLI options and run study diagnostics."""
    parser = argparse.ArgumentParser(description=description)
    add_output_args(parser)
    parser.add_argument(
        "--recompute",
        action="store_true",
        help=(
            "Tolerate cross-platform float differences against historical "
            "validation.csv when replaying locally retrained checkpoints."
        ),
    )
    args = parser.parse_args(argv)
    return run_study_diagnostics(
        spec,
        output_dir=args.output_dir,
        overwrite=args.overwrite,
        recompute=args.recompute,
    )

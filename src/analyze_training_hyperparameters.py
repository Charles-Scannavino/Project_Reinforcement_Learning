"""E11: compare DDQN training hyperparameters on internal validation windows."""

from __future__ import annotations

import argparse
import logging
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from src.rl_trading.experiments import (
    ACTION_COLUMNS_5,
    BASELINES,
    HISTORICAL_POSITIONS,
    HYPERPARAM_BUDGET_KEYS,
    HYPERPARAM_KEYS,
    RESULTS,
    ROOT,
    SEEDS,
    VALIDATION_NUMERIC_METRICS,
    WINDOWS,
    add_output_args,
    add_paired_control_columns,
    atomic_output_dir,
    check_output_target,
    compute_paired_gains,
    load_hyperparam_run,
    require,
    resolve_dual_outputs,
    summarize_runs,
    validate_experiment_panel,
)
from src.rl_trading.experiments import (
    COMMON_CONFIG as COMMON,
)
from src.rl_trading.experiments import (
    FIGURES as FIGURES_ROOT,
)
from src.rl_trading.experiments import (
    HYPERPARAM_EXPERIMENTS as EXPERIMENTS,
)
from src.rl_trading.experiments import (
    run_name as _run_name,
)
from src.rl_trading.plotting import plot_boxplot_by_experiment, save_axes, save_figure

logger = logging.getLogger(__name__)

POSITIONS: np.ndarray = np.array(HISTORICAL_POSITIONS)
COUNTS: list[str] = list(ACTION_COLUMNS_5)
METRICS: list[str] = list(VALIDATION_NUMERIC_METRICS)
PARAMETERS: list[str] = list(HYPERPARAM_KEYS)
BUDGETS: list[str] = list(HYPERPARAM_BUDGET_KEYS)
EXPECTED_NON_CONTROL_UPDATES_PER_WINDOW: int = 799908


def run_name(window: str, experiment: str, seed: int) -> str:
    """Return the canonical run folder name for an E11 hyperparameter run."""
    return _run_name(window, experiment, seed, v4_suffix="hyperparameters")


def load_run(
    window: str,
    experiment: str,
    seed: int,
    *,
    verify_weights: bool = False,
) -> dict[str, Any]:
    """Validate and load one E11 hyperparameter run."""
    return load_hyperparam_run(
        window,
        experiment,
        seed,
        verify_weights=verify_weights,
    )


def summarize(frame: pd.DataFrame, keys: Sequence[str]) -> pd.DataFrame:
    """Aggregate E11 performance, activity, loss, exposure, and compute budgets."""
    extra_aggs: dict[str, tuple[str, str]] = {
        "random_wins": ("random_win", "sum"),
        "mean_final_loss": ("final_loss", "mean"),
        "mean_target_position": ("mean_target_position", "mean"),
        "mean_abs_target_position": ("mean_abs_target_position", "mean"),
        **{key: (key, "first") for key in PARAMETERS + BUDGETS},
    }
    return summarize_runs(frame, keys, extra_aggs=extra_aggs)


def action_summary(frame: pd.DataFrame, keys: Sequence[str]) -> pd.DataFrame:
    """Aggregate discrete action counts and percentage shares across runs."""
    result = frame.groupby(list(keys))[[*COUNTS, "steps"]].sum().reset_index()
    require(
        bool(result[COUNTS].sum(axis=1).eq(result["steps"]).all()),
        "Aggregated E11 action counts do not match total steps",
    )
    for i, column in enumerate(COUNTS):
        result[f"action_{i}_pct"] = 100.0 * result[column] / result["steps"]
    return result


def _render_family_and_budget_figures(
    ordered: pd.DataFrame,
    figures_dir: Path,
) -> None:
    """Render E11 2x2 hyperparameter sensitivity and 2x1 optimizer budget figures."""
    fig, axes = plt.subplots(2, 2, figsize=(12, 8))
    for key, ax in zip(PARAMETERS, axes.flat, strict=True):
        names = [e for e, change in EXPERIMENTS.items() if not change or key in change]
        subset = ordered.loc[names].sort_values(key)
        labels = [
            f"{int(val):,}" + ("*" if exp == "E5d" else "")
            for exp, val in subset[key].items()
        ]
        ax.bar(
            labels,
            subset["mean_return_pct"],
            yerr=subset["std_return_pct"],
            capsize=3,
        )
        ax.axhline(0, color="black", linewidth=0.8)
        ax.set_title(key.replace("_", " "))
        ax.set_ylabel("Return (%)")
    fig.suptitle("E11 - Sensitivity by hyperparameter (* E5d)")
    save_figure(fig, figures_dir / "family_sensitivity.png", dpi=180)

    fig, axes = plt.subplots(2, 1, figsize=(12, 8))
    for key, ax, title in zip(
        BUDGETS[:2],
        axes,
        ("Optimizer updates", "Sampled transitions (including reuse)"),
        strict=True,
    ):
        ordered[key].plot.bar(ax=ax)
        ax.set_title(title)
        ax.ticklabel_format(axis="y", style="plain")
    save_figure(fig, figures_dir / "optimization_budget.png", dpi=180)


def _render_e11_figures(
    frame: pd.DataFrame,
    ordered: pd.DataFrame,
    by_window: pd.DataFrame,
    actions: pd.DataFrame,
    figures_dir: Path,
    scope: str,
) -> None:
    """Render all E11 summary, exposure, action, sensitivity, and window charts."""
    order = list(EXPERIMENTS)
    for column, title, ylabel, name, errors in (
        (
            "mean_return_pct",
            "Mean return and standard deviation",
            "Return (%)",
            "mean_returns",
            ordered["std_return_pct"],
        ),
        (
            "mean_gain_vs_e5d",
            "Mean paired gain versus E5d",
            "Percentage points",
            "paired_gains",
            None,
        ),
        (
            "mean_action_rate",
            "Mean action change rate",
            "Changes (%)",
            "action_changes",
            None,
        ),
    ):
        ax = ordered[column].plot.bar(figsize=(12, 6), yerr=errors, capsize=3)
        save_axes(
            ax,
            figures_dir / f"{name}.png",
            title=f"E11 - {title}",
            ylabel=ylabel,
            dpi=180,
        )

    distribution = actions.set_index("experiment").reindex(order)[
        [f"action_{i}_pct" for i in range(5)]
    ]
    distribution.columns = ["Short 100%", "Cash", "Long 50%", "Long 100%", "Long 200%"]
    ax = distribution.plot.bar(stacked=True, figsize=(12, 6))
    ax.set_ylim(0, 100)
    save_axes(
        ax,
        figures_dir / "action_distribution.png",
        title="E11 - Target position distribution",
        ylabel="Share of decisions (%)",
        dpi=180,
        zero_line=False,
    )

    exposure = 100.0 * ordered[["mean_target_position", "mean_abs_target_position"]]
    exposure.columns = ["Signed target", "Absolute target"]
    save_axes(
        exposure.plot.bar(figsize=(12, 6)),
        figures_dir / "target_exposure.png",
        title="E11 - Target exposure",
        ylabel="Exposure (%)",
        dpi=180,
    )

    _render_family_and_budget_figures(ordered, figures_dir)

    if scope == "v4":
        returns = frame.pivot(
            index="experiment", columns="seed", values="return_pct"
        ).reindex(order)
        ax = returns.plot.bar(figsize=(13, 6))
        ax.axhline(
            float(frame["market_pct"].iloc[0]),
            linestyle="--",
            color="gray",
            label="Market",
        )
        ax.legend()
        save_axes(
            ax,
            figures_dir / "returns_by_seed.png",
            title="E11 - V4 returns by seed",
            ylabel="Return (%)",
            dpi=180,
        )
    else:
        returns = by_window.pivot(
            index="window", columns="experiment", values="mean_return_pct"
        ).reindex(columns=order)
        save_axes(
            returns.plot.bar(figsize=(15, 6)),
            figures_dir / "returns_by_window.png",
            title="E11 - Mean returns by window",
            ylabel="Return (%)",
            dpi=180,
        )
        plot_boxplot_by_experiment(
            frame,
            order,
            figures_dir / "return_distributions.png",
            title="E11 - Return distributions",
            ylabel="Return (%)",
            figsize=(13, 6),
            dpi=180,
        )


def analyze(
    scope: str,
    *,
    output_dir: Path | None = None,
    figures_dir: Path | None = None,
    overwrite: bool = False,
    verify_weights: bool = False,
) -> tuple[Path, Path]:
    """Validate E11 runs for ``scope`` and publish tables and figures atomically."""
    windows = ["V4"] if scope == "v4" else list(WINDOWS)
    suffix = (
        "training_hyperparameters_v4"
        if scope == "v4"
        else "training_hyperparameters_robustness"
    )
    resolved_results = output_dir or (RESULTS / suffix)
    if figures_dir is not None:
        resolved_figures = figures_dir
    elif output_dir is not None:
        resolved_figures = output_dir / "figures"
    else:
        resolved_figures = FIGURES_ROOT / suffix

    check_output_target(resolved_results, overwrite=overwrite)
    check_output_target(resolved_figures, overwrite=overwrite)

    rows = [
        load_run(window, experiment, seed, verify_weights=verify_weights)
        for window in windows
        for experiment in EXPERIMENTS
        for seed in SEEDS
    ]
    frame = pd.DataFrame(rows)
    validate_experiment_panel(frame, expected_rows=36 * len(windows))
    expected_updates_total = EXPECTED_NON_CONTROL_UPDATES_PER_WINDOW * len(windows)
    actual_updates_total = int(frame.loc[frame["experiment"] != "E5d", "updates"].sum())
    require(
        actual_updates_total == expected_updates_total,
        (
            f"Unexpected E11 update budget sum: "
            f"{actual_updates_total} != {expected_updates_total}"
        ),
    )

    frame = add_paired_control_columns(frame, random_col="random_pct")
    overall = summarize(frame, ["experiment"]).sort_values(
        "mean_return_pct", ascending=False
    )
    by_window = summarize(frame, ["window", "experiment"])
    paired = compute_paired_gains(frame)
    actions = action_summary(frame, ["experiment"])
    action_windows = action_summary(frame, ["window", "experiment"])

    order = list(EXPERIMENTS)
    ordered = overall.set_index("experiment").reindex(order)
    budget = ordered[PARAMETERS + BUDGETS].reset_index()

    with atomic_output_dir(resolved_results, overwrite=overwrite) as staging_csv:
        for name, table in (
            ("comparison", frame),
            ("summary_global", overall),
            ("summary_by_window", by_window),
            ("action_summary_global", actions),
            ("action_summary_by_window", action_windows),
            ("optimization_budget", budget),
        ):
            table.to_csv(staging_csv / f"{name}.csv", index=False)
        paired.to_csv(staging_csv / "paired_gains.csv")

    with atomic_output_dir(resolved_figures, overwrite=overwrite) as staging_fig:
        _render_e11_figures(frame, ordered, by_window, actions, staging_fig, scope)

    logger.info(
        "E11 analysis (%s) written to %s and %s",
        scope,
        resolved_results,
        resolved_figures,
    )
    print("\n===== GLOBAL SUMMARY =====")
    print(overall.to_string(index=False))
    print("\n===== OPTIMIZATION BUDGET =====")
    print(budget.to_string(index=False))
    print(f"\nModels analyzed: {len(frame)}")
    print(f"Scope: {scope}")
    print("E11 ANALYSIS OK")
    return resolved_results, resolved_figures


def main(argv: Sequence[str] | None = None) -> tuple[Path, Path]:
    """Parse CLI options and run the E11 hyperparameter analysis."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--scope",
        choices=["v4", "all"],
        default="v4",
        help="Analyze V4 only ('v4') or all four validation windows V1-V4 ('all').",
    )
    parser.add_argument(
        "--verify-weights",
        action="store_true",
        help=(
            "Require local models/*/dqn.pt checkpoints to exist and pass tensor checks."
        ),
    )
    add_output_args(parser, include_figures_dir=True)
    args = parser.parse_args(argv)
    results_dir, figures_dir = resolve_dual_outputs(
        args,
        default_results=RESULTS
        / (
            "training_hyperparameters_v4"
            if args.scope == "v4"
            else "training_hyperparameters_robustness"
        ),
        default_figures=FIGURES_ROOT
        / (
            "training_hyperparameters_v4"
            if args.scope == "v4"
            else "training_hyperparameters_robustness"
        ),
    )
    return analyze(
        args.scope,
        output_dir=results_dir,
        figures_dir=figures_dir,
        overwrite=args.overwrite,
        verify_weights=args.verify_weights,
    )


__all__ = [
    "BASELINES",
    "BUDGETS",
    "COMMON",
    "COUNTS",
    "EXPERIMENTS",
    "METRICS",
    "PARAMETERS",
    "POSITIONS",
    "RESULTS",
    "ROOT",
    "SEEDS",
    "WINDOWS",
    "action_summary",
    "analyze",
    "load_run",
    "main",
    "run_name",
    "summarize",
]


if __name__ == "__main__":
    main()

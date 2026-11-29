"""E10: compare discrete action-space designs on internal validation windows."""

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
    ACTION_SPACE_ALL_POSITIONS as POSITIONS,
)
from src.rl_trading.experiments import (
    ACTION_SPACE_EXPERIMENTS as EXPERIMENTS,
)
from src.rl_trading.experiments import (
    COMMON_CONFIG as COMMON,
)
from src.rl_trading.experiments import (
    FIGURES as FIGURES_ROOT,
)
from src.rl_trading.experiments import (
    HISTORICAL_POSITIONS,
    RESULTS,
    ROOT,
    SEEDS,
    WINDOWS,
    add_output_args,
    add_paired_control_columns,
    atomic_output_dir,
    check_output_target,
    compute_paired_gains,
    load_action_space_run,
    require,
    resolve_dual_outputs,
    summarize_runs,
    validate_experiment_panel,
)
from src.rl_trading.experiments import (
    run_name as _run_name,
)
from src.rl_trading.plotting import plot_boxplot_by_experiment, save_axes

logger = logging.getLogger(__name__)

HISTORICAL: list[float] = list(HISTORICAL_POSITIONS)
ORDER: list[str] = list(EXPERIMENTS)


def run_name(window: str, experiment: str, seed: int) -> str:
    """Return the canonical run folder name for an E10 action-space run."""
    return _run_name(window, experiment, seed, v4_suffix="positions")


def load_run(
    window: str,
    experiment: str,
    seed: int,
    *,
    verify_weights: bool = False,
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """Validate and load one E10 run and its per-position count breakdown."""
    result, distribution = load_action_space_run(
        window,
        experiment,
        seed,
        verify_weights=verify_weights,
    )
    print(f"VALIDATED: {result['run']}")
    return result, distribution


def summarize(frame: pd.DataFrame, keys: Sequence[str]) -> pd.DataFrame:
    """Aggregate E10 performance, exposure, and baseline win rates."""
    return summarize_runs(
        frame,
        keys,
        action_rate_col="mean_action_change_rate_pct",
        extra_aggs={
            "n_actions": ("n_actions", "first"),
            "mean_random_pct": ("random_pct", "mean"),
            "mean_target_position": ("mean_target_position", "mean"),
            "mean_abs_target_position": ("mean_abs_target_position", "mean"),
            "random_wins": ("random_win", "sum"),
        },
    )


def action_summary(actions: pd.DataFrame, keys: Sequence[str]) -> pd.DataFrame:
    """Aggregate discrete target-position usage percentages by group."""
    result = actions.groupby([*keys, "position"], as_index=False).agg(
        available=("available", "first"),
        count=("count", lambda series: series.sum(min_count=1)),
        steps=("steps", "sum"),
    )
    result["pct"] = 100.0 * result["count"] / result["steps"]
    require(
        bool(np.allclose(result.groupby(list(keys))["pct"].sum(), 100.0)),
        "Target position percentages do not sum to 100%",
    )
    return result


def plots(
    frame: pd.DataFrame,
    summary: pd.DataFrame,
    by_window: pd.DataFrame,
    actions: pd.DataFrame,
    folder: Path,
    scope: str,
) -> None:
    """Render all E10 comparison, exposure, action-share, and distribution plots."""
    grouped = summary.set_index("experiment").loc[ORDER]

    _, ax = plt.subplots(figsize=(8, 5))
    ax.bar(ORDER, grouped["mean_return_pct"], yerr=grouped["std_return_pct"], capsize=4)
    save_axes(
        ax,
        folder / "mean_returns.png",
        title="Mean return +/- one SD",
        ylabel="Return (%)",
        grid_y=True,
    )

    _, ax = plt.subplots(figsize=(8, 5))
    ax.bar(ORDER, grouped["mean_gain_vs_e5d"])
    save_axes(
        ax,
        folder / "paired_gains.png",
        title="Paired gain vs E5d",
        ylabel="Percentage points",
        grid_y=True,
    )

    _, ax = plt.subplots(figsize=(8, 5))
    ax.bar(ORDER, grouped["mean_action_change_rate_pct"])
    save_axes(
        ax,
        folder / "action_changes.png",
        title="Mean action change rate",
        ylabel="Changes (%)",
        zero_line=False,
        grid_y=True,
    )

    _, ax = plt.subplots(figsize=(9, 5))
    pivoted_actions = actions.pivot(
        index="experiment", columns="position", values="pct"
    ).reindex(ORDER)
    pivoted_actions.fillna(0).plot.bar(stacked=True, ax=ax, width=0.8)
    ax.set_ylim(0, 100)
    ax.legend(title="Target position", bbox_to_anchor=(1.02, 1), loc="upper left")
    save_axes(
        ax,
        folder / "action_distribution.png",
        title="Target positions (unavailable and unused: see CSV)",
        ylabel="Decisions (%)",
        zero_line=False,
        grid_y=True,
    )

    _, ax = plt.subplots(figsize=(8, 5))
    ax.bar(ORDER, 100.0 * grouped["mean_target_position"], label="Signed target")
    ax.scatter(
        ORDER,
        100.0 * grouped["mean_abs_target_position"],
        marker="D",
        label="Absolute target",
    )
    ax.legend()
    save_axes(
        ax,
        folder / "target_exposure.png",
        title="Mean target exposure",
        ylabel="Target exposure (%)",
        grid_y=True,
    )

    if scope == "v4":
        _, ax = plt.subplots(figsize=(9, 5))
        frame.pivot(index="experiment", columns="seed", values="return_pct").reindex(
            ORDER
        ).plot.bar(ax=ax)
        ax.axhline(
            float(frame["market_pct"].iloc[0]),
            linestyle="--",
            color="grey",
            label="Market",
        )
        ax.legend()
        save_axes(
            ax,
            folder / "returns_by_seed.png",
            title="V4 returns by seed",
            ylabel="Return (%)",
            grid_y=True,
        )
    else:
        _, ax = plt.subplots(figsize=(10, 5))
        by_window.pivot(index="window", columns="experiment", values="mean_return_pct")[
            ORDER
        ].plot.bar(ax=ax)
        ax.legend()
        save_axes(
            ax,
            folder / "returns_by_window.png",
            title="Mean returns by window",
            ylabel="Return (%)",
            grid_y=True,
        )
        plot_boxplot_by_experiment(
            frame,
            ORDER,
            folder / "return_distributions.png",
            title="Returns across windows and seeds",
            ylabel="Return (%)",
            figsize=(8, 5),
            grid_y=True,
        )


def main(argv: Sequence[str] | None = None) -> tuple[Path, Path]:
    """Validate E10 action-space runs and publish tables and figures atomically."""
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

    windows = ["V4"] if args.scope == "v4" else list(WINDOWS)
    suffix = "action_space_v4" if args.scope == "v4" else "action_space_robustness"
    results_dir, figures_dir = resolve_dual_outputs(
        args,
        default_results=RESULTS / suffix,
        default_figures=FIGURES_ROOT / suffix,
    )
    check_output_target(results_dir, overwrite=args.overwrite)
    check_output_target(figures_dir, overwrite=args.overwrite)

    rows: list[dict[str, Any]] = []
    distributions: list[dict[str, Any]] = []
    for window in windows:
        for experiment in EXPERIMENTS:
            for seed in SEEDS:
                row, distribution = load_run(
                    window,
                    experiment,
                    seed,
                    verify_weights=args.verify_weights,
                )
                rows.append(row)
                distributions.extend(distribution)

    frame = pd.DataFrame(rows)
    validate_experiment_panel(
        frame,
        expected_rows=15 * len(windows),
        market_col="market_pct",
    )
    frame = add_paired_control_columns(
        frame,
        random_col="random_pct",
        win_eps=0.0,
    )

    global_summary = summarize(frame, ["experiment"])
    by_window = summarize(frame, ["window", "experiment"])
    paired = compute_paired_gains(frame, order=ORDER)
    actions = pd.DataFrame(distributions)
    global_actions = action_summary(actions, ["experiment"])
    window_actions = action_summary(actions, ["window", "experiment"])

    with atomic_output_dir(results_dir, overwrite=args.overwrite) as staging_csv:
        for name, data in (
            ("comparison.csv", frame),
            ("summary_global.csv", global_summary),
            ("summary_by_window.csv", by_window),
            ("action_distribution.csv", actions),
            ("action_summary_global.csv", global_actions),
            ("action_summary_by_window.csv", window_actions),
        ):
            data.to_csv(staging_csv / name, index=False)
        paired.to_csv(staging_csv / "paired_gains.csv")

    with atomic_output_dir(figures_dir, overwrite=args.overwrite) as staging_fig:
        plots(frame, global_summary, by_window, global_actions, staging_fig, args.scope)

    logger.info(
        "E10 analysis (%s) written to %s and %s", args.scope, results_dir, figures_dir
    )
    print(global_summary.to_string(index=False))
    print(f"Models analyzed: {len(frame)}")
    print(f"Scope: {args.scope}")
    print("E10 ANALYSIS OK")
    return results_dir, figures_dir


__all__ = [
    "COMMON",
    "EXPERIMENTS",
    "HISTORICAL",
    "ORDER",
    "POSITIONS",
    "ROOT",
    "SEEDS",
    "WINDOWS",
    "action_summary",
    "load_run",
    "main",
    "plots",
    "run_name",
    "summarize",
]


if __name__ == "__main__":
    main()

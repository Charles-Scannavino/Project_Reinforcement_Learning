"""E9: compare discount-factor (gamma) experiments on internal validation windows."""

from __future__ import annotations

import argparse
import logging
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import pandas as pd

from src.rl_trading.experiments import (
    FIGURES as FIGURES_ROOT,
)
from src.rl_trading.experiments import (
    GAMMA_EXPERIMENTS as EXPERIMENTS,
)
from src.rl_trading.experiments import (
    RESULTS,
    ROOT,
    SEEDS,
    WINDOWS,
    add_output_args,
    add_paired_control_columns,
    atomic_output_dir,
    check_output_target,
    compute_paired_gains,
    load_gamma_run,
    resolve_dual_outputs,
    summarize_runs,
    validate_experiment_panel,
)
from src.rl_trading.experiments import (
    run_name as _run_name,
)
from src.rl_trading.plotting import plot_boxplot_by_experiment, save_axes

logger = logging.getLogger(__name__)


def run_name(window: str, experiment: str, seed: int) -> str:
    """Return the canonical run folder name for an E9 gamma run."""
    return _run_name(window, experiment, seed, v4_suffix="gamma")


def load_run(window: str, experiment: str, seed: int) -> dict[str, Any]:
    """Validate and load one E9 discount-factor run."""
    return load_gamma_run(window, experiment, seed)


def summarize(frame: pd.DataFrame, group: Sequence[str]) -> pd.DataFrame:
    """Aggregate E9 metrics across seeds and/or validation windows."""
    return summarize_runs(frame, group)


def _render_gamma_figures(
    frame: pd.DataFrame,
    overall: pd.DataFrame,
    by_window: pd.DataFrame,
    figures_dir: Path,
    scope: str,
) -> None:
    """Render E9 return, paired-gain, activity, and distribution figures."""
    order = list(EXPERIMENTS)
    ordered = overall.sort_values("gamma").set_index("experiment")

    save_axes(
        ordered["mean_return_pct"].plot.bar(
            figsize=(10, 6),
            yerr=ordered["std_return_pct"],
            capsize=4,
        ),
        figures_dir / "mean_returns.png",
        title="E9 - Mean return and standard deviation",
        ylabel="Portfolio return (%)",
    )
    save_axes(
        ordered["mean_gain_vs_e5d"].plot.bar(figsize=(10, 6)),
        figures_dir / "paired_gains.png",
        title="E9 - Mean paired gain versus E5d",
        ylabel="Percentage points",
    )
    save_axes(
        ordered["mean_action_rate"].plot.bar(figsize=(10, 6)),
        figures_dir / "action_changes.png",
        title="E9 - Mean action change rate",
        ylabel="Action changes (%)",
    )

    if scope == "v4":
        returns = frame.pivot(
            index="experiment",
            columns="seed",
            values="return_pct",
        ).reindex(order)
        save_axes(
            returns.plot.bar(figsize=(11, 6)),
            figures_dir / "returns_by_seed.png",
            title="E9 - V4 returns by seed",
            ylabel="Portfolio return (%)",
        )
    else:
        returns = by_window.pivot(
            index="window",
            columns="experiment",
            values="mean_return_pct",
        ).reindex(columns=order)
        save_axes(
            returns.plot.bar(figsize=(12, 6)),
            figures_dir / "returns_by_window.png",
            title="E9 - Returns by validation window",
            ylabel="Portfolio return (%)",
        )
        plot_boxplot_by_experiment(
            frame,
            order,
            figures_dir / "return_distributions.png",
            title="E9 - Return distributions",
        )


def main(argv: Sequence[str] | None = None) -> tuple[Path, Path]:
    """Validate E9 gamma sweep runs and publish summary tables and figures."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--scope",
        choices=["v4", "all"],
        default="v4",
        help="Analyze V4 only ('v4') or all four validation windows V1-V4 ('all').",
    )
    add_output_args(parser, include_figures_dir=True)
    args = parser.parse_args(argv)

    windows = ["V4"] if args.scope == "v4" else list(WINDOWS)
    suffix = "gamma_v4" if args.scope == "v4" else "gamma_robustness"
    results_dir, figures_dir = resolve_dual_outputs(
        args,
        default_results=RESULTS / suffix,
        default_figures=FIGURES_ROOT / suffix,
    )
    check_output_target(results_dir, overwrite=args.overwrite)
    check_output_target(figures_dir, overwrite=args.overwrite)

    frame = pd.DataFrame(
        [
            load_run(window, experiment, seed)
            for window in windows
            for experiment in EXPERIMENTS
            for seed in SEEDS
        ]
    )
    validate_experiment_panel(frame, expected_rows=len(windows) * 15)
    frame = add_paired_control_columns(frame)

    overall = summarize(frame, ["experiment", "gamma"]).sort_values(
        "mean_return_pct", ascending=False
    )
    by_window = summarize(frame, ["window", "experiment", "gamma"])
    paired = compute_paired_gains(frame)

    with atomic_output_dir(results_dir, overwrite=args.overwrite) as staging_csv:
        frame.to_csv(staging_csv / "comparison.csv", index=False)
        overall.to_csv(staging_csv / "summary_global.csv", index=False)
        by_window.to_csv(staging_csv / "summary_by_window.csv", index=False)
        paired.to_csv(staging_csv / "paired_gains.csv")

    with atomic_output_dir(figures_dir, overwrite=args.overwrite) as staging_fig:
        _render_gamma_figures(frame, overall, by_window, staging_fig, args.scope)

    logger.info(
        "E9 analysis (%s) written to %s and %s", args.scope, results_dir, figures_dir
    )
    print("\n===== GLOBAL SUMMARY =====")
    print(overall.to_string(index=False))
    print("\n===== PAIRED GAINS =====")
    print(paired.to_string())
    print(f"\nModels analyzed: {len(frame)}")
    print(f"Scope: {args.scope}")
    print("E9 ANALYSIS OK")
    return results_dir, figures_dir


__all__ = [
    "EXPERIMENTS",
    "RESULTS",
    "ROOT",
    "SEEDS",
    "WINDOWS",
    "load_run",
    "main",
    "run_name",
    "summarize",
]


if __name__ == "__main__":
    main()

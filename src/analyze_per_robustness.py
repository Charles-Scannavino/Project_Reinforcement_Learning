"""E8: evaluate Prioritized Experience Replay robustness across V1-V4."""

from __future__ import annotations

import argparse
import logging
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import pandas as pd

from src.rl_trading.experiments import (
    COMMON_CONFIG as COMMON,
)
from src.rl_trading.experiments import (
    FIGURES as FIGURES_ROOT,
)
from src.rl_trading.experiments import (
    PER_EXPERIMENTS as EXPERIMENTS,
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
    load_per_run,
    resolve_dual_outputs,
    summarize_runs,
    validate_experiment_panel,
)
from src.rl_trading.experiments import (
    run_name as _run_name,
)
from src.rl_trading.plotting import plot_boxplot_by_experiment, save_axes

logger = logging.getLogger(__name__)

OUTPUT: Path = RESULTS / "per_robustness"
FIGURES: Path = FIGURES_ROOT / "per_robustness"


def run_name(window: str, experiment: str, seed: int) -> str:
    """Return the canonical run folder name for an E8 PER run."""
    return _run_name(window, experiment, seed, v4_suffix="per")


def load_run(window: str, experiment: str, seed: int) -> dict[str, Any]:
    """Validate and load one E8 PER run across V1-V4."""
    return load_per_run(window, experiment, seed)


def summarize(frame: pd.DataFrame, group: Sequence[str]) -> pd.DataFrame:
    """Aggregate E8 robustness metrics over the given grouping columns."""
    return summarize_runs(frame, group)


def main(argv: Sequence[str] | None = None) -> tuple[Path, Path]:
    """Validate all 60 E8 runs across V1-V4 and publish tables and figures."""
    parser = argparse.ArgumentParser(description=__doc__)
    add_output_args(parser, include_figures_dir=True)
    args = parser.parse_args(argv)

    results_dir, figures_dir = resolve_dual_outputs(
        args,
        default_results=OUTPUT,
        default_figures=FIGURES,
    )
    check_output_target(results_dir, overwrite=args.overwrite)
    check_output_target(figures_dir, overwrite=args.overwrite)

    rows = [
        load_run(window, experiment, seed)
        for window in WINDOWS
        for experiment in EXPERIMENTS
        for seed in SEEDS
    ]
    frame = pd.DataFrame(rows)
    validate_experiment_panel(frame, expected_rows=60)
    frame = add_paired_control_columns(frame)

    by_window = summarize(frame, ["experiment", "window"])
    overall = summarize(frame, ["experiment"]).sort_values(
        "mean_return_pct", ascending=False
    )
    paired = compute_paired_gains(frame)

    order = list(EXPERIMENTS)
    returns = by_window.pivot(
        index="window",
        columns="experiment",
        values="mean_return_pct",
    ).reindex(columns=order)
    activity = by_window.pivot(
        index="window",
        columns="experiment",
        values="mean_action_rate",
    ).reindex(columns=order)

    with atomic_output_dir(results_dir, overwrite=args.overwrite) as staging_csv:
        frame.to_csv(staging_csv / "comparison.csv", index=False)
        by_window.to_csv(staging_csv / "summary_by_window.csv", index=False)
        overall.to_csv(staging_csv / "summary_global.csv", index=False)
        paired.to_csv(staging_csv / "paired_gains.csv")

    with atomic_output_dir(figures_dir, overwrite=args.overwrite) as staging_fig:
        save_axes(
            returns.plot.bar(figsize=(12, 6)),
            staging_fig / "returns_by_window.png",
            title="E8 - Mean returns by validation window",
            ylabel="Portfolio return (%)",
        )
        save_axes(
            overall.set_index("experiment")["mean_return_pct"].plot.bar(
                figsize=(10, 6)
            ),
            staging_fig / "global_returns.png",
            title="E8 - Overall mean return",
            ylabel="Portfolio return (%)",
        )
        save_axes(
            overall.set_index("experiment")["mean_gain_vs_e5d"].plot.bar(
                figsize=(10, 6)
            ),
            staging_fig / "paired_gains.png",
            title="E8 - Mean paired gain versus E5d",
            ylabel="Percentage points",
        )
        save_axes(
            activity.plot.bar(figsize=(12, 6)),
            staging_fig / "activity_by_window.png",
            title="E8 - Action change rate by window",
            ylabel="Action changes (%)",
        )
        plot_boxplot_by_experiment(
            frame,
            order,
            staging_fig / "return_distributions.png",
            title="E8 - Return distribution across windows and seeds",
        )

    logger.info("E8 robustness analysis written to %s and %s", results_dir, figures_dir)
    print("\n===== RESULTS BY WINDOW =====")
    print(returns.to_string())
    print("\n===== GLOBAL SUMMARY =====")
    print(overall.to_string(index=False))
    print("\nE8 ROBUSTNESS ANALYSIS OK")
    return results_dir, figures_dir


__all__ = [
    "COMMON",
    "EXPERIMENTS",
    "FIGURES",
    "OUTPUT",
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

"""E8: compare Prioritized Experience Replay (PER) experiments on V4."""

from __future__ import annotations

import argparse
import logging
from collections.abc import Sequence
from pathlib import Path

import pandas as pd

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
    add_output_args,
    check_output_target,
    load_per_run,
    resolve_dual_outputs,
)
from src.rl_trading.plotting import save_axes

logger = logging.getLogger(__name__)

FIGURES: Path = FIGURES_ROOT / "per"


def main(argv: Sequence[str] | None = None) -> tuple[Path, Path]:
    """Aggregate E8 V4 PER results, compute paired gains vs. E5d, and plot charts."""
    parser = argparse.ArgumentParser(description=__doc__)
    add_output_args(parser, include_figures_dir=True)
    args = parser.parse_args(argv)

    results_dir, figures_dir = resolve_dual_outputs(
        args,
        default_results=RESULTS,
        default_figures=FIGURES,
    )

    csv_paths = (
        results_dir / "E8_comparison.csv",
        results_dir / "E8_summary.csv",
        results_dir / "E8_gains_vs_E5d.csv",
    )
    fig_paths = (
        figures_dir / "returns_by_seed.png",
        figures_dir / "mean_returns.png",
        figures_dir / "action_changes.png",
    )
    for path in (*csv_paths, *fig_paths):
        check_output_target(path, overwrite=args.overwrite)

    rows = [
        load_per_run("V4", experiment, seed, include_training_stats=True)
        for experiment in EXPERIMENTS
        for seed in SEEDS
    ]
    comparison = pd.DataFrame(rows)

    summary = (
        comparison.groupby("experiment")
        .agg(
            runs=("seed", "count"),
            mean_return_pct=("return_pct", "mean"),
            std_return_pct=("return_pct", "std"),
            min_return_pct=("return_pct", "min"),
            max_return_pct=("return_pct", "max"),
            mean_excess_pct=("excess_pct", "mean"),
            mean_action_changes=("action_changes", "mean"),
        )
        .sort_values("mean_return_pct", ascending=False)
        .reset_index()
    )

    paired = comparison.pivot(
        index="experiment",
        columns="seed",
        values="return_pct",
    )
    gains = paired.subtract(paired.loc["E5d"], axis=1)
    gains["mean_gain"] = gains.mean(axis=1)

    results_dir.mkdir(parents=True, exist_ok=True)
    figures_dir.mkdir(parents=True, exist_ok=True)

    comparison.to_csv(csv_paths[0], index=False)
    summary.to_csv(csv_paths[1], index=False)
    gains.to_csv(csv_paths[2])

    ax = paired.reindex(list(EXPERIMENTS)).plot.bar(figsize=(10, 6))
    save_axes(
        ax,
        fig_paths[0],
        title="E8 - Returns by seed on V4",
        ylabel="Portfolio return (%)",
    )

    ax = summary.set_index("experiment")["mean_return_pct"].plot.bar(figsize=(10, 6))
    save_axes(
        ax,
        fig_paths[1],
        title="E8 - Mean portfolio return on V4",
        ylabel="Mean return (%)",
    )

    ax = summary.set_index("experiment")["mean_action_changes"].plot.bar(
        figsize=(10, 6)
    )
    save_axes(
        ax,
        fig_paths[2],
        title="E8 - Trading activity on V4",
        ylabel="Mean action changes",
        zero_line=False,
    )

    logger.info("E8 V4 analysis written to %s and %s", results_dir, figures_dir)
    print("\n===== E8 SUMMARY =====")
    print(summary.to_string(index=False))
    print("\n===== PAIRED GAINS VS E5d =====")
    print(gains.to_string())
    print("\nE8 ANALYSIS OK")
    return results_dir, figures_dir


__all__ = ["EXPERIMENTS", "FIGURES", "RESULTS", "ROOT", "SEEDS", "main"]


if __name__ == "__main__":
    main()

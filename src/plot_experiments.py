"""Generate presentation figures from published B0-E7 results and frozen diagnostics."""

from __future__ import annotations

import argparse
import logging
from collections.abc import Sequence
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from src.rl_trading.experiments import (
    FIGURES,
    RESULTS,
    ROOT,
    add_output_args,
    atomic_output_dir,
    require,
)
from src.rl_trading.plotting import save_figure

logger = logging.getLogger(__name__)

EXPERIMENTS: list[str] = [
    "B0",
    "E1",
    "E2",
    "E3a",
    "E3b",
    "E3c",
    "E3d",
    "E4a",
    "E4b",
    "E4c",
    "E5a",
    "E5b",
    "E5c",
    "E5d",
    "E6a",
    "E6b",
    "E6c",
    "E6d",
    "E7",
]

EXPERIMENT_FAMILIES: tuple[tuple[str, list[str]], ...] = (
    ("learning_rate", ["E3a", "E3b", "E1", "E3c", "E3d"]),
    ("network_width", ["E4a", "E4b", "E1", "E4c"]),
    ("exploration", ["E1", "E5a", "E5b", "E5c", "E5d"]),
    ("reward_penalty", ["E1", "E6a", "E6b", "E6c", "E6d"]),
)


def _save_presentation_fig(fig: plt.Figure, output: Path, name: str) -> None:
    save_figure(fig, output / f"{name}.png", dpi=180, bbox_inches="tight")


def _plot_robustness_heatmap(output: Path) -> None:
    windows = pd.read_csv(RESULTS / "R_by_window.csv")
    matrix = (
        windows.pivot(index="strategy", columns="window", values="mean_return") * 100.0
    )
    fig, ax = plt.subplots(figsize=(8, 6))
    bound = float(np.abs(matrix.to_numpy()).max())
    image = ax.imshow(matrix, cmap="RdBu", vmin=-bound, vmax=bound, aspect="auto")
    ax.set_xticks(range(len(matrix.columns)), matrix.columns)
    ax.set_yticks(range(len(matrix.index)), matrix.index)
    for row_idx, row in enumerate(matrix.to_numpy()):
        for col_idx, value in enumerate(row):
            ax.text(
                col_idx, row_idx, f"{value:.2f}", ha="center", va="center", fontsize=8
            )
    fig.colorbar(image, ax=ax, label="Mean return (%)")
    ax.set_title("Retrospective temporal robustness")
    _save_presentation_fig(fig, output, "robustness_heatmap")


def _plot_final_training_curves(output: Path) -> None:
    history = pd.read_csv(RESULTS / "final" / "training.csv")
    complete = history.loc[history["completed"]]
    for column, title in (
        ("total_reward", "Training reward"),
        ("mean_loss", "Mean MSE"),
    ):
        fig, ax = plt.subplots(figsize=(7, 4))
        ax.plot(complete["episode"], complete[column], "o-")
        ax.set(xlabel="Complete episode", ylabel=title, title=f"Final DDQN: {title}")
        _save_presentation_fig(fig, output, column)


def experiment_figures(output: Path) -> None:
    """Render B0-E7 summary, family sensitivity, heatmap, and training figures."""
    runs = pd.read_csv(RESULTS / "B0_E1_E2_E3_E4_E5_E6_E7_comparison.csv")
    require(
        len(runs) == 57 and not bool(runs.duplicated(["experiment", "seed"]).any()),
        "Unexpected B0-E7 experiment comparison table",
    )

    table = runs.groupby("experiment")["portfolio_return"].agg(["mean", "std"])
    table = table.reindex(EXPERIMENTS) * 100.0

    fig, ax = plt.subplots(figsize=(12, 5))
    ax.bar(table.index, table["mean"], yerr=table["std"], capsize=3)
    ax.axhline(0, color="black", linewidth=0.8)
    ax.set(ylabel="Return (%)", title="V4: mean and sample SD over three seeds")
    _save_presentation_fig(fig, output, "01_experiments")

    fig, ax = plt.subplots(figsize=(12, 5))
    for seed, group in runs.groupby("seed"):
        series = group.set_index("experiment").reindex(EXPERIMENTS)
        ax.plot(EXPERIMENTS, series["portfolio_return"] * 100.0, "o-", label=str(seed))
    ax.axhline(0, color="black", linewidth=0.8)
    ax.legend(title="Seed")
    ax.set(ylabel="Return (%)", title="V4: sensitivity to random seed")
    _save_presentation_fig(fig, output, "02_seeds")

    for name, ids in EXPERIMENT_FAMILIES:
        fig, ax = plt.subplots(figsize=(7, 4))
        ax.bar(ids, table.loc[ids, "mean"], yerr=table.loc[ids, "std"], capsize=3)
        ax.set(ylabel="Return (%)", title=f"{name.replace('_', ' ').title()} — V4")
        ax.axhline(0, color="black", linewidth=0.8)
        _save_presentation_fig(fig, output, name)

    changes = runs.groupby("experiment")["action_changes"].mean()
    fig, ax = plt.subplots(figsize=(7, 4))
    penalty_ids = EXPERIMENT_FAMILIES[-1][1]
    ax.bar(penalty_ids, changes.loc[penalty_ids])
    ax.set(ylabel="Mean action changes", title="Reward penalty: action changes on V4")
    _save_presentation_fig(fig, output, "penalty_action_changes")

    _plot_robustness_heatmap(output)
    _plot_final_training_curves(output)


def trajectory_figures(output: Path, period: str) -> None:
    """Render frozen-model trajectory, position, action, and drawdown figures."""
    folder = RESULTS / "analysis" / period
    trace = pd.read_csv(folder / "portfolio_history.csv", parse_dates=["date_utc"])
    actions = pd.read_csv(folder / "action_distribution.csv")
    risks = pd.read_csv(folder / "risk_metrics.csv")

    fig, ax = plt.subplots(figsize=(11, 5))
    for ep, group in trace.groupby("episode"):
        ax.plot(
            group["date_utc"],
            group["portfolio_value"] / group["portfolio_value"].iloc[0],
            alpha=0.65,
            label=f"Episode {ep}",
        )
    first = trace.loc[trace["episode"] == 1]
    ax.plot(
        first["date_utc"],
        first["price"] / first["price"].iloc[0],
        color="black",
        linewidth=2,
        label="Market",
    )
    ax.set(ylabel="Value / initial value", title=f"{period}: frozen-model diagnostics")
    ax.legend(ncol=3, fontsize=8)
    _save_presentation_fig(fig, output, "portfolio_vs_market")

    fig, ax = plt.subplots(figsize=(11, 4))
    ax.step(first["date_utc"], first["target_position"], where="post", label="Target")
    ax.plot(first["date_utc"], first["real_position"], label="Real", alpha=0.7)
    ax.set(ylabel="Exposure ratio", title="Episode 1 (pre-specified illustration)")
    ax.legend()
    _save_presentation_fig(fig, output, "positions_episode_1")

    fig, ax = plt.subplots(figsize=(7, 4))
    distribution = actions.groupby("position")["count"].sum()
    ax.bar(distribution.index.astype(str), distribution / distribution.sum() * 100.0)
    ax.set(xlabel="Target position", ylabel="Decisions (%)", title="All ten episodes")
    _save_presentation_fig(fig, output, "action_distribution")

    fig, ax = plt.subplots(figsize=(7, 4))
    for series, group in risks.groupby("series"):
        ax.plot(group["episode"], group["max_drawdown"] * 100.0, "o-", label=series)
    ax.set(xlabel="Episode", ylabel="Maximum drawdown (%)", title="Drawdown comparison")
    ax.legend()
    _save_presentation_fig(fig, output, "drawdown")


def main(argv: Sequence[str] | None = None) -> Path:
    """Parse CLI options and generate experiment or frozen-model presentation plots."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--period",
        choices=["V4", "official"],
        default=None,
        help=(
            "Plot frozen-model diagnostics for the given period instead of "
            "B0-E7 figures."
        ),
    )
    add_output_args(parser)
    args = parser.parse_args(argv)

    dest_dir = args.output_dir or (FIGURES / (args.period or "experiments"))
    with atomic_output_dir(dest_dir, overwrite=args.overwrite) as staging:
        if args.period:
            trajectory_figures(staging, args.period)
        else:
            experiment_figures(staging)

    logger.info("Presentation figures written to %s", dest_dir)
    print("FIGURES OK:", dest_dir)
    return dest_dir


__all__ = [
    "EXPERIMENTS",
    "RESULTS",
    "ROOT",
    "experiment_figures",
    "main",
    "trajectory_figures",
]


if __name__ == "__main__":
    main()

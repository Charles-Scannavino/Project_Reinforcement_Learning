"""Plot reconciled trading costs and accounting attribution for the frozen DDQN."""

from __future__ import annotations

import argparse
import logging
from collections.abc import Mapping, Sequence
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

from src.rl_trading.experiments import (
    FIGURES,
    RESULTS,
    ROOT,
    add_output_args,
    atomic_output_dir,
    require,
    require_allclose,
)
from src.rl_trading.plotting import save_figure

logger = logging.getLogger(__name__)

SOURCE: Path = RESULTS / "cost_analysis"
OUTPUT: Path = FIGURES / "cost_analysis"
PERIODS: list[str] = ["V4", "official"]
EXPECTED_EPISODES: int = 10
EXPECTED_TRANSITIONS: int = 7430


def load_results(
    source: Path = SOURCE,
) -> tuple[dict[str, pd.DataFrame], dict[str, pd.DataFrame]]:
    """Load and validate reconciled cost summaries and transaction histories.

    Args:
        source: Root directory containing per-period cost CSV folders.

    Returns:
        Tuple ``(summaries, histories)`` keyed by period name.
    """
    summaries: dict[str, pd.DataFrame] = {}
    histories: dict[str, pd.DataFrame] = {}

    for period in PERIODS:
        folder = source / period
        summaries[period] = pd.read_csv(folder / "cost_summary.csv")
        histories[period] = pd.read_csv(folder / "transaction_history.csv")
        require(
            len(summaries[period]) == EXPECTED_EPISODES,
            f"{period}: expected {EXPECTED_EPISODES} cost summary rows",
        )
        require(
            len(histories[period]) == EXPECTED_TRANSITIONS,
            f"{period}: expected {EXPECTED_TRANSITIONS} transaction rows",
        )

    return summaries, histories


def plot_attribution(
    summaries: Mapping[str, pd.DataFrame],
    output: Path,
) -> Path:
    """Plot 10-episode mean waterfall accounting attribution per evaluation period."""
    fig, axes = plt.subplots(1, 2, figsize=(12, 5), sharey=True)

    for ax, period in zip(axes, PERIODS, strict=True):
        means = summaries[period].mean(numeric_only=True)
        initial = float(means["initial_value"])
        contributions = [
            float(means["holding_pnl"]),
            -float(means["commissions"]),
            float(means["net_interest_effect"]),
        ]
        values = [initial]
        for change in contributions:
            values.append(values[-1] + change)

        require_allclose(
            values[-1],
            means["final_value"],
            atol=1e-7,
            rtol=1e-9,
            message=f"{period} waterfall attribution does not match final_value",
        )

        ax.bar(0, initial, color="#64748b")
        for i, change in enumerate(contributions, start=1):
            bottom = min(values[i - 1], values[i])
            color = "#15803d" if change >= 0 else "#b91c1c"
            ax.bar(i, abs(change), bottom=bottom, color=color)
            ax.annotate(
                f"{change:+.3f}",
                (i, max(values[i - 1], values[i])),
                xytext=(0, 5),
                textcoords="offset points",
                ha="center",
                fontsize=9,
            )

        ax.bar(4, values[-1], color="#2563eb")
        ax.set_xticks(
            range(5),
            ["Initial", "Holding", "Fees", "Interest", "Final"],
            rotation=25,
        )
        ax.set_title(period)
        ax.set_ylabel("Simulated USDT")
        ax.margins(y=0.15)

    fig.suptitle("Mean accounting attribution over 10 episodes")
    dest = output / "performance_attribution.png"
    save_figure(fig, dest, dpi=180, bbox_inches="tight")
    return dest


def plot_commissions(
    histories: Mapping[str, pd.DataFrame],
    output: Path,
) -> Path:
    """Plot average cumulative trading commissions over hourly steps."""
    fig, ax = plt.subplots(figsize=(10, 5))

    for period, history in histories.items():
        ordered = history.sort_values(["episode", "step"]).copy()
        ordered["cumulative_commission"] = ordered.groupby("episode")[
            "commission"
        ].cumsum()
        average = ordered.groupby("step")["cumulative_commission"].mean()
        ax.plot(average.index, average.values, label=period)

    ax.set(
        xlabel="Hourly decision",
        ylabel="Cumulative commissions (USDT)",
        title="Average cumulative trading commissions",
    )
    ax.legend()
    ax.grid(alpha=0.2)
    dest = output / "cumulative_commissions.png"
    save_figure(fig, dest, dpi=180, bbox_inches="tight")
    return dest


def plot_turnover(
    summaries: Mapping[str, pd.DataFrame],
    output: Path,
) -> Path:
    """Plot mean cumulative turnover per episode for V4 vs. official test."""
    fig, ax = plt.subplots(figsize=(7, 5))
    values = [
        float(summaries[period]["cumulative_turnover"].mean()) for period in PERIODS
    ]
    ax.bar(PERIODS, values)
    ax.set(
        ylabel="Cumulative traded notional / pre-trade value",
        title="Mean cumulative turnover per episode",
    )
    dest = output / "turnover_comparison.png"
    save_figure(fig, dest, dpi=180, bbox_inches="tight")
    return dest


def plot_episodes(
    summaries: Mapping[str, pd.DataFrame],
    output: Path,
) -> Path:
    """Plot per-episode holding P&L, commissions, and net P&L bars."""
    fig, axes = plt.subplots(2, 1, figsize=(11, 8))

    for ax, period in zip(axes, PERIODS, strict=True):
        frame = summaries[period]
        x = frame["episode"].to_numpy()
        ax.bar(x - 0.25, frame["holding_pnl"], width=0.25, label="Holding P&L")
        ax.bar(x, -frame["commissions"], width=0.25, label="Commissions")
        ax.bar(x + 0.25, frame["net_pnl"], width=0.25, label="Net P&L")
        ax.axhline(0, color="black", linewidth=0.8)
        ax.set(title=period, xlabel="Episode", ylabel="Simulated USDT")
        ax.set_xticks(x)
        ax.legend()

    dest = output / "episode_attribution.png"
    save_figure(fig, dest, dpi=180, bbox_inches="tight")
    return dest


def main(argv: Sequence[str] | None = None) -> Path:
    """Render all four reconciled cost-analysis figures atomically."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--source-dir",
        type=Path,
        default=None,
        help="Root directory holding V4/ and official/ cost CSVs.",
    )
    add_output_args(parser)
    args = parser.parse_args(argv)

    source = args.source_dir or SOURCE
    dest_dir = args.output_dir or OUTPUT
    summaries, histories = load_results(source)

    with atomic_output_dir(dest_dir, overwrite=args.overwrite) as staging:
        plot_attribution(summaries, staging)
        plot_commissions(histories, staging)
        plot_turnover(summaries, staging)
        plot_episodes(summaries, staging)
        require(len(list(staging.glob("*.png"))) == 4, "Expected 4 cost figures")

    logger.info("Cost figures written to %s", dest_dir)
    print("COST FIGURES OK:", dest_dir)
    return dest_dir


__all__ = [
    "OUTPUT",
    "PERIODS",
    "ROOT",
    "SOURCE",
    "load_results",
    "main",
    "plot_attribution",
    "plot_commissions",
    "plot_episodes",
    "plot_turnover",
]


if __name__ == "__main__":
    main()

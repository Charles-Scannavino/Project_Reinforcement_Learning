"""Plot reconciled trading costs of the frozen DDQN."""

import tempfile
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

plt.switch_backend("Agg")

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "results" / "cost_analysis"
OUTPUT = ROOT / "figures" / "cost_analysis"

PERIODS = ["V4", "official"]


def save(fig, output, name):
    fig.tight_layout()

    fig.savefig(
        output / f"{name}.png",
        dpi=180,
        bbox_inches="tight",
    )

    plt.close(fig)


def load_results():
    summaries = {}
    histories = {}

    for period in PERIODS:
        folder = SOURCE / period

        summaries[period] = pd.read_csv(folder / "cost_summary.csv")

        histories[period] = pd.read_csv(folder / "transaction_history.csv")

        assert len(summaries[period]) == 10
        assert len(histories[period]) == 7430

    return summaries, histories


def plot_attribution(summaries, output):
    fig, axes = plt.subplots(
        1,
        2,
        figsize=(12, 5),
        sharey=True,
    )

    for ax, period in zip(axes, PERIODS, strict=True):
        means = summaries[period].mean(numeric_only=True)

        initial = means["initial_value"]

        contributions = [
            means["holding_pnl"],
            -means["commissions"],
            means["net_interest_effect"],
        ]

        values = [initial]

        for change in contributions:
            values.append(values[-1] + change)

        np.testing.assert_allclose(
            values[-1],
            means["final_value"],
            atol=1e-7,
        )

        ax.bar(0, initial, color="#64748b")

        for i, change in enumerate(contributions, start=1):
            bottom = min(
                values[i - 1],
                values[i],
            )

            color = "#15803d" if change >= 0 else "#b91c1c"

            ax.bar(
                i,
                abs(change),
                bottom=bottom,
                color=color,
            )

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
            [
                "Initial",
                "Holding",
                "Fees",
                "Interest",
                "Final",
            ],
            rotation=25,
        )

        ax.set_title(period)
        ax.set_ylabel("Simulated USDT")
        ax.margins(y=0.15)

    fig.suptitle("Mean accounting attribution over 10 episodes")

    save(fig, output, "performance_attribution")


def plot_commissions(histories, output):
    fig, ax = plt.subplots(figsize=(10, 5))

    for period, history in histories.items():
        history = history.sort_values(["episode", "step"]).copy()

        history["cumulative_commission"] = history.groupby("episode")[
            "commission"
        ].cumsum()

        average = history.groupby("step")["cumulative_commission"].mean()

        ax.plot(
            average.index,
            average.values,
            label=period,
        )

    ax.set(
        xlabel="Hourly decision",
        ylabel="Cumulative commissions (USDT)",
        title="Average cumulative trading commissions",
    )

    ax.legend()
    ax.grid(alpha=0.2)

    save(fig, output, "cumulative_commissions")


def plot_turnover(summaries, output):
    fig, ax = plt.subplots(figsize=(7, 5))

    values = [summaries[p]["cumulative_turnover"].mean() for p in PERIODS]

    ax.bar(PERIODS, values)

    ax.set(
        ylabel="Cumulative traded notional / pre-trade value",
        title="Mean cumulative turnover per episode",
    )

    save(fig, output, "turnover_comparison")


def plot_episodes(summaries, output):
    fig, axes = plt.subplots(
        2,
        1,
        figsize=(11, 8),
    )

    for ax, period in zip(axes, PERIODS, strict=True):
        s = summaries[period]
        x = s["episode"].to_numpy()

        ax.bar(
            x - 0.25,
            s["holding_pnl"],
            width=0.25,
            label="Holding P&L",
        )

        ax.bar(
            x,
            -s["commissions"],
            width=0.25,
            label="Commissions",
        )

        ax.bar(
            x + 0.25,
            s["net_pnl"],
            width=0.25,
            label="Net P&L",
        )

        ax.axhline(0, color="black", linewidth=0.8)

        ax.set(
            title=period,
            xlabel="Episode",
            ylabel="Simulated USDT",
        )

        ax.set_xticks(x)
        ax.legend()

    save(fig, output, "episode_attribution")


def main():
    if OUTPUT.exists():
        raise FileExistsError(OUTPUT)

    summaries, histories = load_results()

    OUTPUT.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    with tempfile.TemporaryDirectory(dir=OUTPUT.parent) as tmp:
        dest = Path(tmp) / "figures"
        dest.mkdir()

        plot_attribution(summaries, dest)
        plot_commissions(histories, dest)
        plot_turnover(summaries, dest)
        plot_episodes(summaries, dest)

        assert len(list(dest.glob("*.png"))) == 4

        dest.rename(OUTPUT)

    print("COST FIGURES OK:", OUTPUT)


if __name__ == "__main__":
    main()

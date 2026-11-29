from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

plt.switch_backend("Agg")

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "results" / "training_hyperparameters_diagnostics"
OUTPUT = ROOT / "figures" / "training_hyperparameters_diagnostics"

ORDER = ["E5d"] + [f"E11{x}" for x in "abcdefghijk"]


def save(ax, title, ylabel, filename):
    ax.set_title(title)
    ax.set_ylabel(ylabel)
    ax.axhline(0, color="black", linewidth=0.8)
    ax.figure.tight_layout()
    ax.figure.savefig(OUTPUT / filename, dpi=200)
    plt.close(ax.figure)


def main():
    summary = pd.read_csv(SOURCE / "run_summary.csv")
    global_metrics = pd.read_csv(SOURCE / "summary_global.csv")
    windows = pd.read_csv(SOURCE / "summary_by_window.csv")
    history = pd.read_csv(SOURCE / "transaction_history.csv")

    assert len(summary) == 144
    assert len(global_metrics) == 12
    assert len(windows) == 48
    assert len(history) == 105264

    overall = global_metrics.set_index("experiment").reindex(ORDER)

    if OUTPUT.exists():
        raise FileExistsError(OUTPUT)

    OUTPUT.mkdir(parents=True)

    # 1. Commissions.
    ax = overall["commissions"].plot.bar(figsize=(13, 6))
    save(
        ax,
        "Mean trading commissions",
        "USDT",
        "commissions.png",
    )

    # 2. Turnover by window.
    turnover = windows.pivot(
        index="window",
        columns="experiment",
        values="cumulative_turnover",
    ).reindex(columns=ORDER)

    ax = turnover.plot.bar(figsize=(15, 6), colormap="tab20")
    save(
        ax,
        "Cumulative turnover by window",
        "Turnover",
        "turnover_by_window.png",
    )

    # 3. Maximum drawdown.
    ax = (100 * overall["max_drawdown"]).plot.bar(figsize=(13, 6))
    save(
        ax,
        "Mean maximum drawdown",
        "Drawdown (%)",
        "max_drawdown.png",
    )

    # 4. Hourly volatility.
    ax = (100 * overall["hourly_volatility"]).plot.bar(figsize=(13, 6))
    save(
        ax,
        "Mean hourly volatility",
        "Volatility (%)",
        "hourly_volatility.png",
    )

    # 5. Risk-adjusted returns.
    ratios = overall[["hourly_sharpe_rf0", "hourly_sortino_rf0"]].rename(
        columns={
            "hourly_sharpe_rf0": "Sharpe",
            "hourly_sortino_rf0": "Sortino",
        }
    )

    ax = ratios.plot.bar(figsize=(14, 6))
    save(
        ax,
        "Hourly risk-adjusted returns",
        "Ratio",
        "risk_adjusted_returns.png",
    )

    # 6. P&L decomposition.
    pnl = pd.DataFrame(
        {
            "Holding P&L": overall["holding_pnl"],
            "Commissions": -overall["commissions"],
            "Net interest": overall["net_interest_effect"],
            "Net P&L": 1000 * overall["total_return"],
        }
    )

    ax = pnl.plot.bar(figsize=(15, 6))
    save(
        ax,
        "Portfolio P&L decomposition",
        "USDT",
        "pnl_decomposition.png",
    )

    # 7. Return versus commissions.
    _, ax = plt.subplots(figsize=(13, 6))

    for experiment in ORDER:
        group = summary.loc[summary["experiment"] == experiment]

        ax.scatter(
            group["commissions"],
            100 * group["total_return"],
            label=experiment,
            color=plt.get_cmap("tab20")(ORDER.index(experiment)),
            alpha=0.8,
        )

    ax.set_xlabel("Commissions (USDT)")
    ax.legend()

    save(
        ax,
        "Portfolio returns versus commissions",
        "Return (%)",
        "returns_vs_commissions.png",
    )

    # 8. Distribution by target position.
    actions = pd.crosstab(
        history["experiment"],
        history["target_position"],
    ).reindex(
        index=ORDER,
        columns=[-1, 0, 0.5, 1, 2],
        fill_value=0,
    )

    assert actions.sum(axis=1).eq(8772).all()

    actions = actions.div(actions.sum(axis=1), axis=0) * 100

    actions.columns = [
        "Short 100%",
        "Cash",
        "Long 50%",
        "Long 100%",
        "Long 200%",
    ]

    ax = actions.plot.bar(stacked=True, figsize=(15, 6))
    ax.set_ylim(0, 100)

    save(
        ax,
        "Target position distribution",
        "Action share (%)",
        "action_distribution.png",
    )

    # 9. Exposure.
    exposure = (
        100
        * overall[
            [
                "mean_target_position",
                "mean_abs_target_position",
                "mean_absolute_real_position",
            ]
        ]
    )

    exposure.columns = [
        "Signed target",
        "Absolute target",
        "Absolute real position",
    ]

    ax = exposure.plot.bar(figsize=(14, 6))

    save(
        ax,
        "Mean portfolio exposure",
        "Exposure (%)",
        "exposure.png",
    )

    # 10. Mean portfolio trajectories.
    fig, axes = plt.subplots(2, 2, figsize=(18, 12))

    for window, ax in zip(
        ["V1", "V2", "V3", "V4"],
        axes.flat,
        strict=True,
    ):
        for experiment in ORDER:
            group = history.loc[
                (history["window"] == window) & (history["experiment"] == experiment)
            ]

            curve = group.groupby("step")["value_after"].mean()
            curve.loc[0] = 1000.0
            curve = curve.sort_index()

            ax.plot(
                curve.index,
                curve.values,
                label=experiment,
                color=plt.get_cmap("tab20")(ORDER.index(experiment)),
            )

        ax.axhline(1000, color="black", linestyle="--")
        ax.set_title(window)
        ax.set_xlabel("Hourly step")
        ax.set_ylabel("Portfolio value (USDT)")
        ax.legend(ncol=3, fontsize=8)

    fig.suptitle("Mean portfolio trajectories by validation window")
    fig.tight_layout()
    fig.savefig(OUTPUT / "portfolio_trajectories.png", dpi=200)
    plt.close(fig)

    print("E11 FINANCIAL FIGURES OK")
    print("Figures:", len(list(OUTPUT.glob("*.png"))))


if __name__ == "__main__":
    main()

"""Generate presentation figures from published results and frozen diagnostics."""

import argparse
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

plt.switch_backend("Agg")

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"
EXPERIMENTS = [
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


def save(fig, output, name):
    fig.tight_layout()
    fig.savefig(output / f"{name}.png", dpi=180, bbox_inches="tight")
    plt.close(fig)


def experiment_figures(output):
    runs = pd.read_csv(RESULTS / "B0_E1_E2_E3_E4_E5_E6_E7_comparison.csv")
    if len(runs) != 57 or runs.duplicated(["experiment", "seed"]).any():
        raise ValueError("Unexpected experiment table")
    table = runs.groupby("experiment")["portfolio_return"].agg(["mean", "std"])
    table = table.reindex(EXPERIMENTS) * 100
    fig, ax = plt.subplots(figsize=(12, 5))
    ax.bar(table.index, table["mean"], yerr=table["std"], capsize=3)
    ax.axhline(0, color="black", linewidth=0.8)
    ax.set(ylabel="Return (%)", title="V4: mean and sample SD over three seeds")
    save(fig, output, "01_experiments")
    fig, ax = plt.subplots(figsize=(12, 5))
    for seed, group in runs.groupby("seed"):
        series = group.set_index("experiment").reindex(EXPERIMENTS)
        ax.plot(EXPERIMENTS, series["portfolio_return"] * 100, "o-", label=str(seed))
    ax.axhline(0, color="black", linewidth=0.8)
    ax.legend(title="Seed")
    ax.set(ylabel="Return (%)", title="V4: sensitivity to random seed")
    save(fig, output, "02_seeds")
    families = [
        ("learning_rate", ["E3a", "E3b", "E1", "E3c", "E3d"]),
        ("network_width", ["E4a", "E4b", "E1", "E4c"]),
        ("exploration", ["E1", "E5a", "E5b", "E5c", "E5d"]),
        ("reward_penalty", ["E1", "E6a", "E6b", "E6c", "E6d"]),
    ]
    for name, ids in families:
        fig, ax = plt.subplots(figsize=(7, 4))
        ax.bar(ids, table.loc[ids, "mean"], yerr=table.loc[ids, "std"], capsize=3)
        ax.set(ylabel="Return (%)", title=name.replace("_", " ").title() + " — V4")
        ax.axhline(0, color="black", linewidth=0.8)
        save(fig, output, name)
    changes = runs.groupby("experiment")["action_changes"].mean()
    fig, ax = plt.subplots(figsize=(7, 4))
    ids = families[-1][1]
    ax.bar(ids, changes.loc[ids])
    ax.set(ylabel="Mean action changes", title="Reward penalty: action changes on V4")
    save(fig, output, "penalty_action_changes")
    windows = pd.read_csv(RESULTS / "R_by_window.csv")
    matrix = (
        windows.pivot(index="strategy", columns="window", values="mean_return") * 100
    )
    fig, ax = plt.subplots(figsize=(8, 6))
    bound = np.abs(matrix.to_numpy()).max()
    im = ax.imshow(matrix, cmap="RdBu", vmin=-bound, vmax=bound, aspect="auto")
    ax.set_xticks(range(len(matrix.columns)), matrix.columns)
    ax.set_yticks(range(len(matrix.index)), matrix.index)
    for i, row in enumerate(matrix.to_numpy()):
        for j, val in enumerate(row):
            ax.text(j, i, f"{val:.2f}", ha="center", va="center", fontsize=8)
    fig.colorbar(im, ax=ax, label="Mean return (%)")
    ax.set_title("Retrospective temporal robustness")
    save(fig, output, "robustness_heatmap")
    history = pd.read_csv(RESULTS / "final" / "training.csv")
    complete = history.loc[history["completed"]]
    for column, title in [
        ("total_reward", "Training reward"),
        ("mean_loss", "Mean MSE"),
    ]:
        fig, ax = plt.subplots(figsize=(7, 4))
        ax.plot(complete["episode"], complete[column], "o-")
        ax.set(xlabel="Complete episode", ylabel=title, title=f"Final DDQN: {title}")
        save(fig, output, column)


def trajectory_figures(output, period):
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
    save(fig, output, "portfolio_vs_market")
    fig, ax = plt.subplots(figsize=(11, 4))
    ax.step(first["date_utc"], first["target_position"], where="post", label="Target")
    ax.plot(first["date_utc"], first["real_position"], label="Real", alpha=0.7)
    ax.set(ylabel="Exposure ratio", title="Episode 1 (pre-specified illustration)")
    ax.legend()
    save(fig, output, "positions_episode_1")
    fig, ax = plt.subplots(figsize=(7, 4))
    distribution = actions.groupby("position")["count"].sum()
    ax.bar(distribution.index.astype(str), distribution / distribution.sum() * 100)
    ax.set(xlabel="Target position", ylabel="Decisions (%)", title="All ten episodes")
    save(fig, output, "action_distribution")
    fig, ax = plt.subplots(figsize=(7, 4))
    for series, group in risks.groupby("series"):
        ax.plot(group["episode"], group["max_drawdown"] * 100, "o-", label=series)
    ax.set(xlabel="Episode", ylabel="Maximum drawdown (%)", title="Drawdown comparison")
    ax.legend()
    save(fig, output, "drawdown")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--period", choices=["V4", "official"])
    args = parser.parse_args(argv)
    output = ROOT / "figures" / (args.period or "experiments")
    output.mkdir(parents=True, exist_ok=False)
    if args.period:
        trajectory_figures(output, args.period)
    else:
        experiment_figures(output)
    print("FIGURES OK:", output)


if __name__ == "__main__":
    main()

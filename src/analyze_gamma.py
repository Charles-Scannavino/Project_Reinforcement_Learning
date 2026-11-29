"""Compare discount factor experiments on internal validation windows."""

import argparse
import json

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from src.analyze_per_robustness import COMMON, ROOT, SEEDS, WINDOWS

EXPERIMENTS = {
    "E9a": 0.90,
    "E9b": 0.95,
    "E9c": 0.98,
    "E5d": 0.99,
    "E9d": 0.995,
}

RESULTS = ROOT / "results"


def run_name(window, experiment, seed):
    if window == "V4":
        if experiment == "E5d":
            return f"E5d_exploration_seed{seed}"

        return f"{experiment}_gamma_seed{seed}"

    return f"R_{window}_{experiment}_seed{seed}"


def load_run(window, experiment, seed):
    run = run_name(window, experiment, seed)
    folder = RESULTS / run
    gamma = EXPERIMENTS[experiment]

    config = json.loads((folder / "config.json").read_text(encoding="utf-8"))

    start, end, steps = WINDOWS[window]

    expected = {
        **COMMON,
        "gamma": gamma,
        "seed": seed,
        "train_start": "2025-08-17",
        "train_end_exclusive": start,
        "validation_start": start,
        "validation_end_exclusive": end,
    }

    for key, value in expected.items():
        assert config[key] == value, (run, key)

    assert config.get("replay", "uniform") == "uniform"
    assert config.get("turnover_penalty", 0) == 0
    assert config.get("window", "V4") == window

    training = pd.read_csv(folder / "training.csv")
    validation = pd.read_csv(folder / "validation.csv")

    assert training.iloc[-1]["global_step"] == 80000
    assert training.iloc[-1]["updates"] == 19751
    assert np.isclose(training.iloc[-1]["epsilon"], 0.1)
    assert np.isfinite(training["mean_loss"].dropna()).all()

    agent = validation.loc[validation["agent"] == "DDQN"]

    assert len(agent) == 1

    row = agent.iloc[0].to_dict()

    assert row["seed"] == seed
    assert row["steps"] == steps
    assert not row["terminated"]
    assert row["truncated"]
    assert np.isfinite(row["portfolio_return"])
    assert np.isfinite(row["total_reward"])

    assert sum(row[f"action_{i}_count"] for i in range(5)) == steps

    return {
        "window": window,
        "experiment": experiment,
        "gamma": gamma,
        "run": run,
        **row,
        "return_pct": 100 * row["portfolio_return"],
        "excess_pct": 100 * row["excess_return"],
        "action_change_rate_pct": (100 * row["action_changes"] / steps),
        "training_reward": training["total_reward"].sum(),
        "final_loss": training.iloc[-1]["mean_loss"],
    }


def summarize(frame, group):
    return (
        frame.groupby(group)
        .agg(
            runs=("seed", "count"),
            mean_return_pct=("return_pct", "mean"),
            std_return_pct=("return_pct", "std"),
            worst_return_pct=("return_pct", "min"),
            best_return_pct=("return_pct", "max"),
            mean_excess_pct=("excess_pct", "mean"),
            mean_gain_vs_e5d=("gain_vs_e5d", "mean"),
            mean_action_changes=("action_changes", "mean"),
            mean_action_rate=("action_change_rate_pct", "mean"),
            positive_runs=("positive", "sum"),
            market_wins=("market_win", "sum"),
            e5d_wins=("e5d_win", "sum"),
        )
        .reset_index()
    )


def save_plot(ax, title, ylabel, path):
    ax.set_title(title)
    ax.set_ylabel(ylabel)
    ax.axhline(0, color="black", linewidth=0.8)
    ax.figure.tight_layout()
    ax.figure.savefig(path, dpi=200)
    plt.close(ax.figure)


def main():
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--scope",
        choices=["v4", "all"],
        default="v4",
    )

    args = parser.parse_args()

    windows = ["V4"] if args.scope == "v4" else list(WINDOWS)

    suffix = "gamma_v4" if args.scope == "v4" else "gamma_robustness"

    output = RESULTS / suffix
    figures = ROOT / "figures" / suffix

    if output.exists() or figures.exists():
        raise FileExistsError("Analysis output already exists")

    frame = pd.DataFrame(
        [
            load_run(window, experiment, seed)
            for window in windows
            for experiment in EXPERIMENTS
            for seed in SEEDS
        ]
    )

    assert len(frame) == len(windows) * 15

    assert not frame.duplicated(["window", "experiment", "seed"]).any()

    assert frame.groupby(["window", "experiment"]).size().eq(3).all()

    assert frame.groupby("window")["market_return"].nunique().eq(1).all()

    baseline = frame.loc[
        frame["experiment"] == "E5d",
        ["window", "seed", "return_pct"],
    ].rename(columns={"return_pct": "e5d_return_pct"})

    frame = frame.merge(
        baseline,
        on=["window", "seed"],
        validate="many_to_one",
    )

    assert len(frame) == len(windows) * 15

    frame["gain_vs_e5d"] = frame["return_pct"] - frame["e5d_return_pct"]

    frame["positive"] = frame["return_pct"] > 0
    frame["market_win"] = frame["excess_pct"] > 1e-9
    frame["e5d_win"] = frame["gain_vs_e5d"] > 1e-9

    overall = summarize(frame, ["experiment", "gamma"]).sort_values(
        "mean_return_pct", ascending=False
    )

    by_window = summarize(frame, ["window", "experiment", "gamma"])

    paired = frame.pivot(
        index=["window", "seed"],
        columns="experiment",
        values="gain_vs_e5d",
    )

    output.mkdir(parents=True)
    figures.mkdir(parents=True)

    frame.to_csv(output / "comparison.csv", index=False)
    overall.to_csv(output / "summary_global.csv", index=False)
    by_window.to_csv(output / "summary_by_window.csv", index=False)
    paired.to_csv(output / "paired_gains.csv")

    ordered = overall.sort_values("gamma").set_index("experiment")

    ax = ordered["mean_return_pct"].plot.bar(
        figsize=(10, 6),
        yerr=ordered["std_return_pct"],
        capsize=4,
    )

    save_plot(
        ax,
        "E9 - Mean return and standard deviation",
        "Portfolio return (%)",
        figures / "mean_returns.png",
    )

    ax = ordered["mean_gain_vs_e5d"].plot.bar(figsize=(10, 6))

    save_plot(
        ax,
        "E9 - Mean paired gain versus E5d",
        "Percentage points",
        figures / "paired_gains.png",
    )

    ax = ordered["mean_action_rate"].plot.bar(figsize=(10, 6))

    save_plot(
        ax,
        "E9 - Mean action change rate",
        "Action changes (%)",
        figures / "action_changes.png",
    )

    if args.scope == "v4":
        returns = frame.pivot(
            index="experiment",
            columns="seed",
            values="return_pct",
        ).reindex(list(EXPERIMENTS))

        ax = returns.plot.bar(figsize=(11, 6))

        save_plot(
            ax,
            "E9 - V4 returns by seed",
            "Portfolio return (%)",
            figures / "returns_by_seed.png",
        )

    else:
        returns = by_window.pivot(
            index="window",
            columns="experiment",
            values="mean_return_pct",
        ).reindex(columns=list(EXPERIMENTS))

        ax = returns.plot.bar(figsize=(12, 6))

        save_plot(
            ax,
            "E9 - Returns by validation window",
            "Portfolio return (%)",
            figures / "returns_by_window.png",
        )

        groups = [
            frame.loc[frame["experiment"] == name, "return_pct"].to_numpy()
            for name in EXPERIMENTS
        ]

        _, ax = plt.subplots(figsize=(10, 6))
        ax.boxplot(groups)

        ax.set_xticks(
            range(1, len(EXPERIMENTS) + 1),
            list(EXPERIMENTS),
        )

        save_plot(
            ax,
            "E9 - Return distributions",
            "Portfolio return (%)",
            figures / "return_distributions.png",
        )

    print("\n===== GLOBAL SUMMARY =====")
    print(overall.to_string(index=False))

    print("\n===== PAIRED GAINS =====")
    print(paired.to_string())

    print(f"\nModels analyzed: {len(frame)}")
    print(f"Scope: {args.scope}")
    print("E9 ANALYSIS OK")


if __name__ == "__main__":
    main()

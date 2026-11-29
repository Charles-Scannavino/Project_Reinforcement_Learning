import json
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"
OUTPUT = RESULTS / "per_robustness"
FIGURES = ROOT / "figures" / "per_robustness"

WINDOWS = {
    "V1": ("2026-04-17", "2026-05-17", 719),
    "V2": ("2026-05-17", "2026-06-17", 743),
    "V3": ("2026-06-17", "2026-07-17", 719),
    "V4": ("2026-07-17", "2026-08-17", 743),
}

EXPERIMENTS = {
    "E5d": None,
    "E8u": 0.0,
    "E8a": 0.3,
    "E8b": 0.6,
    "E8c": 1.0,
}

SEEDS = (42, 43, 44)

COMMON = {
    "algorithm": "ddqn",
    "feature_set": "base",
    "device": "cpu",
    "steps": 80000,
    "lr": 0.0001,
    "gamma": 0.99,
    "hidden_size": 128,
    "buffer_size": 50000,
    "batch_size": 64,
    "target_update_freq": 250,
    "learning_starts": 1000,
    "train_freq": 4,
    "epsilon_decay_steps": 40000,
    "epsilon_min": 0.1,
}


def run_name(window, experiment, seed):
    if window == "V4":
        if experiment == "E5d":
            return f"E5d_exploration_seed{seed}"

        return f"{experiment}_per_seed{seed}"

    return f"R_{window}_{experiment}_seed{seed}"


def load_run(window, experiment, seed):
    run = run_name(window, experiment, seed)
    folder = RESULTS / run
    alpha = EXPERIMENTS[experiment]

    config = json.loads((folder / "config.json").read_text(encoding="utf-8"))

    training = pd.read_csv(folder / "training.csv")
    validation = pd.read_csv(folder / "validation.csv")

    start, end, steps = WINDOWS[window]

    for key, value in COMMON.items():
        assert config[key] == value, (run, key)

    assert config["seed"] == seed
    assert config["train_start"] == "2025-08-17"
    assert config["train_end_exclusive"] == start
    assert config["validation_start"] == start
    assert config["validation_end_exclusive"] == end

    if experiment != "E5d" or window != "V4":
        assert config["window"] == window
        assert config["turnover_penalty"] == 0

    if alpha is not None:
        assert config["replay"] == "per"
        assert config["per_alpha"] == alpha
        assert config["per_beta_start"] == 0.4
        assert config["per_beta_end"] == 1.0
        assert config["per_updates"] == 19751

    assert training.iloc[-1]["global_step"] == 80000
    assert training.iloc[-1]["updates"] == 19751

    agent = validation.loc[validation["agent"] == "DDQN"]

    assert len(agent) == 1

    row = agent.iloc[0].to_dict()

    assert row["seed"] == seed
    assert row["steps"] == steps
    assert not row["terminated"]
    assert row["truncated"]

    assert sum(row[f"action_{i}_count"] for i in range(5)) == steps

    return {
        "window": window,
        "experiment": experiment,
        "alpha": alpha,
        "run": run,
        **row,
        "return_pct": 100 * row["portfolio_return"],
        "excess_pct": 100 * row["excess_return"],
        "action_change_rate_pct": (100 * row["action_changes"] / steps),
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


def save_plot(ax, title, ylabel, filename):
    ax.set_title(title)
    ax.set_ylabel(ylabel)
    ax.axhline(0, color="black", linewidth=0.8)
    ax.figure.tight_layout()
    ax.figure.savefig(FIGURES / filename, dpi=200)
    plt.close(ax.figure)


def main():
    rows = [
        load_run(window, experiment, seed)
        for window in WINDOWS
        for experiment in EXPERIMENTS
        for seed in SEEDS
    ]

    frame = pd.DataFrame(rows)

    assert len(frame) == 60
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
        how="left",
        validate="many_to_one",
    )

    frame["gain_vs_e5d"] = frame["return_pct"] - frame["e5d_return_pct"]

    frame["positive"] = frame["return_pct"] > 0
    frame["market_win"] = frame["excess_pct"] > 1e-9
    frame["e5d_win"] = frame["gain_vs_e5d"] > 1e-9

    by_window = summarize(frame, ["experiment", "window"])

    overall = summarize(frame, ["experiment"]).sort_values(
        "mean_return_pct", ascending=False
    )

    paired = frame.pivot(
        index=["window", "seed"],
        columns="experiment",
        values="gain_vs_e5d",
    )

    returns = by_window.pivot(
        index="window",
        columns="experiment",
        values="mean_return_pct",
    ).reindex(columns=EXPERIMENTS)

    activity = by_window.pivot(
        index="window",
        columns="experiment",
        values="mean_action_rate",
    ).reindex(columns=EXPERIMENTS)

    if OUTPUT.exists() or FIGURES.exists():
        raise FileExistsError("Robustness output already exists")

    OUTPUT.mkdir(parents=True)
    FIGURES.mkdir(parents=True)

    frame.to_csv(OUTPUT / "comparison.csv", index=False)

    by_window.to_csv(OUTPUT / "summary_by_window.csv", index=False)

    overall.to_csv(OUTPUT / "summary_global.csv", index=False)

    paired.to_csv(OUTPUT / "paired_gains.csv")

    ax = returns.plot.bar(figsize=(12, 6))

    save_plot(
        ax,
        "E8 - Mean returns by validation window",
        "Portfolio return (%)",
        "returns_by_window.png",
    )

    ax = overall.set_index("experiment")["mean_return_pct"].plot.bar(figsize=(10, 6))

    save_plot(
        ax,
        "E8 - Overall mean return",
        "Portfolio return (%)",
        "global_returns.png",
    )

    ax = overall.set_index("experiment")["mean_gain_vs_e5d"].plot.bar(figsize=(10, 6))

    save_plot(
        ax,
        "E8 - Mean paired gain versus E5d",
        "Percentage points",
        "paired_gains.png",
    )

    ax = activity.plot.bar(figsize=(12, 6))

    save_plot(
        ax,
        "E8 - Action change rate by window",
        "Action changes (%)",
        "activity_by_window.png",
    )

    groups = [
        frame.loc[
            frame["experiment"] == name,
            "return_pct",
        ].to_numpy()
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
        "E8 - Return distribution across windows and seeds",
        "Portfolio return (%)",
        "return_distributions.png",
    )

    print("\n===== RESULTS BY WINDOW =====")
    print(returns.to_string())

    print("\n===== GLOBAL SUMMARY =====")
    print(overall.to_string(index=False))

    print("\nE8 ROBUSTNESS ANALYSIS OK")


if __name__ == "__main__":
    main()

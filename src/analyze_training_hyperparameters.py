"""E11: compare DDQN training hyperparameters on internal validation windows."""

import argparse
import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import torch

plt.switch_backend("Agg")

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"
SEEDS = (42, 43, 44)
WINDOWS = {
    "V1": ("2026-04-17", "2026-05-17", 719),
    "V2": ("2026-05-17", "2026-06-17", 743),
    "V3": ("2026-06-17", "2026-07-17", 719),
    "V4": ("2026-07-17", "2026-08-17", 743),
}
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
EXPERIMENTS = {
    "E5d": {},
    "E11a": {"buffer_size": 10000},
    "E11b": {"buffer_size": 25000},
    "E11c": {"buffer_size": 100000},
    "E11d": {"batch_size": 32},
    "E11e": {"batch_size": 128},
    "E11f": {"batch_size": 256},
    "E11g": {"target_update_freq": 100},
    "E11h": {"target_update_freq": 500},
    "E11i": {"target_update_freq": 1000},
    "E11j": {"train_freq": 1},
    "E11k": {"train_freq": 8},
}
POSITIONS = np.array([-1, 0, 0.5, 1, 2])
COUNTS = [f"action_{i}_count" for i in range(5)]
BASELINES = ["Random", "BuyAndHold", "Cash", "Short"]
METRICS = ["portfolio_return", "market_return", "excess_return", "total_reward"]
PARAMETERS = ["buffer_size", "batch_size", "target_update_freq", "train_freq"]
BUDGETS = ["updates", "sampled_transitions", "target_syncs", "buffer_occupancy"]


def run_name(window, experiment, seed):
    if window == "V4":
        if experiment == "E5d":
            return f"E5d_exploration_seed{seed}"
        return f"{experiment}_hyperparameters_seed{seed}"
    return f"R_{window}_{experiment}_seed{seed}"


def load_run(window, experiment, seed):
    run = run_name(window, experiment, seed)
    folder = RESULTS / run
    config = json.loads((folder / "config.json").read_text(encoding="utf-8"))
    start, end, steps = WINDOWS[window]
    expected = {
        **COMMON,
        **EXPERIMENTS[experiment],
        "seed": seed,
        "train_start": "2025-08-17",
        "train_end_exclusive": start,
        "validation_start": start,
        "validation_end_exclusive": end,
    }
    for key, value in expected.items():
        assert config[key] == value, (run, key, config[key], value)
    assert config.get("replay", "uniform") == "uniform", run
    assert config.get("turnover_penalty", 0) == 0, run
    assert config.get("window", "V4") == window, run
    assert config.get("positions", POSITIONS.tolist()) == POSITIONS.tolist(), run
    training = pd.read_csv(folder / "training.csv")
    last = training.iloc[-1]
    freq = config["train_freq"]
    first = max(config["learning_starts"], config["batch_size"])
    updates = config["steps"] // freq - (first - 1) // freq
    assert last["global_step"] == config["steps"], run
    assert training["episode_steps"].sum() == config["steps"], run
    assert last["updates"] == updates, run
    assert np.isclose(last["epsilon"], 0.1), run
    assert np.isfinite(training["mean_loss"].dropna()).all(), run
    assert np.isfinite(last["mean_loss"]), run
    assert np.isfinite(training["total_reward"]).all(), run
    validation = pd.read_csv(folder / "validation.csv").set_index("agent")
    reference = pd.read_csv(
        RESULTS / run_name(window, "E5d", seed) / "validation.csv"
    ).set_index("agent")
    assert len(validation) == 5 and set(validation.index) == {"DDQN", *BASELINES}, run
    assert validation["seed"].eq(seed).all(), run
    assert validation["steps"].eq(steps).all(), run
    assert validation["truncated"].eq(True).all(), run
    assert validation["terminated"].eq(False).all(), run
    counts = validation[COUNTS].to_numpy(dtype=float)
    assert np.isfinite(counts).all() and (counts >= 0).all(), run
    assert (counts == counts.astype(int)).all(), run
    assert validation[COUNTS].sum(axis=1).eq(steps).all(), run
    assert np.isfinite(validation[METRICS]).all().all(), run
    assert validation["action_changes"].between(0, steps).all(), run
    assert (
        validation["market_return"].eq(reference.loc["DDQN", "market_return"]).all()
    ), run
    columns = METRICS + ["action_changes"] + COUNTS
    for baseline in BASELINES:
        assert np.allclose(
            validation.loc[baseline, columns].astype(float),
            reference.loc[baseline, columns].astype(float),
            atol=1e-10,
            rtol=0,
        ), (run, baseline)
    weights = torch.load(
        ROOT / "models" / run / "dqn.pt", map_location="cpu", weights_only=True
    )
    assert sum(t.numel() for t in weights.values()) == 18181, run
    assert all(torch.isfinite(t).all().item() for t in weights.values()), run
    row = validation.loc["DDQN"].to_dict()
    action_counts = np.array([row[c] for c in COUNTS], dtype=int)
    return {
        "window": window,
        "experiment": experiment,
        "run": run,
        **row,
        **{key: config[key] for key in PARAMETERS},
        "gamma": config["gamma"],
        "updates": updates,
        "sampled_transitions": updates * config["batch_size"],
        "target_syncs": updates // config["target_update_freq"],
        "buffer_occupancy": min(config["steps"], config["buffer_size"]),
        "return_pct": 100 * row["portfolio_return"],
        "market_pct": 100 * row["market_return"],
        "excess_pct": 100 * row["excess_return"],
        "action_change_rate_pct": 100 * row["action_changes"] / steps,
        "mean_target_position": np.dot(POSITIONS, action_counts) / steps,
        "mean_abs_target_position": np.dot(np.abs(POSITIONS), action_counts) / steps,
        "training_reward": training["total_reward"].sum(),
        "final_loss": last["mean_loss"],
        "random_pct": 100 * validation.loc["Random", "portfolio_return"],
    }


def summarize(frame, keys):
    return (
        frame.groupby(keys)
        .agg(
            runs=("seed", "size"),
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
            random_wins=("random_win", "sum"),
            mean_final_loss=("final_loss", "mean"),
            mean_target_position=("mean_target_position", "mean"),
            mean_abs_target_position=("mean_abs_target_position", "mean"),
            **{key: (key, "first") for key in PARAMETERS + BUDGETS},
        )
        .reset_index()
    )


def action_summary(frame, keys):
    result = frame.groupby(keys)[COUNTS + ["steps"]].sum().reset_index()
    assert result[COUNTS].sum(axis=1).eq(result["steps"]).all()
    for i, column in enumerate(COUNTS):
        result[f"action_{i}_pct"] = 100 * result[column] / result["steps"]
    return result


def save_plot(ax, title, ylabel, path, zero=True):
    ax.set_title(title)
    ax.set_ylabel(ylabel)
    if zero:
        ax.axhline(0, color="black", linewidth=0.8)
    ax.figure.tight_layout()
    ax.figure.savefig(path, dpi=180)
    plt.close(ax.figure)


def analyze(scope):
    windows = ["V4"] if scope == "v4" else list(WINDOWS)
    suffix = (
        "training_hyperparameters_v4"
        if scope == "v4"
        else "training_hyperparameters_robustness"
    )
    output, figures = RESULTS / suffix, ROOT / "figures" / suffix
    if output.exists() or figures.exists():
        raise FileExistsError(
            "Analysis output already exists; preserve it before rerunning"
        )
    rows = [load_run(w, e, s) for w in windows for e in EXPERIMENTS for s in SEEDS]
    frame = pd.DataFrame(rows)
    assert len(frame) == 36 * len(windows)
    assert not frame.duplicated(["window", "experiment", "seed"]).any()
    assert frame.groupby(["window", "experiment"]).size().eq(3).all()
    assert frame.groupby("window")["market_return"].nunique().eq(1).all()
    assert frame.loc[frame["experiment"] != "E5d", "updates"].sum() == 799908 * len(
        windows
    )
    baseline = frame.loc[
        frame["experiment"] == "E5d", ["window", "seed", "return_pct"]
    ].rename(columns={"return_pct": "e5d_return_pct"})
    frame = frame.merge(baseline, on=["window", "seed"], validate="many_to_one")
    assert len(frame) == 36 * len(windows)
    frame["gain_vs_e5d"] = frame["return_pct"] - frame["e5d_return_pct"]
    frame["positive"] = frame["return_pct"] > 0
    frame["market_win"] = frame["excess_pct"] > 1e-9
    frame["e5d_win"] = frame["gain_vs_e5d"] > 1e-9
    frame["random_win"] = frame["return_pct"] - frame["random_pct"] > 1e-9
    overall = summarize(frame, ["experiment"]).sort_values(
        "mean_return_pct", ascending=False
    )
    by_window = summarize(frame, ["window", "experiment"])
    paired = frame.pivot(
        index=["window", "seed"], columns="experiment", values="gain_vs_e5d"
    )
    actions = action_summary(frame, ["experiment"])
    action_windows = action_summary(frame, ["window", "experiment"])
    order = list(EXPERIMENTS)
    ordered = overall.set_index("experiment").reindex(order)
    budget = ordered[PARAMETERS + BUDGETS].reset_index()
    output.mkdir(parents=True)
    figures.mkdir(parents=True)
    for name, table in [
        ("comparison", frame),
        ("summary_global", overall),
        ("summary_by_window", by_window),
        ("action_summary_global", actions),
        ("action_summary_by_window", action_windows),
        ("optimization_budget", budget),
    ]:
        table.to_csv(output / f"{name}.csv", index=False)
    paired.to_csv(output / "paired_gains.csv")
    for column, title, ylabel, name, errors in [
        (
            "mean_return_pct",
            "Mean return and standard deviation",
            "Return (%)",
            "mean_returns",
            ordered["std_return_pct"],
        ),
        (
            "mean_gain_vs_e5d",
            "Mean paired gain versus E5d",
            "Percentage points",
            "paired_gains",
            None,
        ),
        (
            "mean_action_rate",
            "Mean action change rate",
            "Changes (%)",
            "action_changes",
            None,
        ),
    ]:
        ax = ordered[column].plot.bar(figsize=(12, 6), yerr=errors, capsize=3)
        save_plot(ax, f"E11 - {title}", ylabel, figures / f"{name}.png")
    distribution = actions.set_index("experiment").reindex(order)[
        [f"action_{i}_pct" for i in range(5)]
    ]
    distribution.columns = ["Short 100%", "Cash", "Long 50%", "Long 100%", "Long 200%"]
    ax = distribution.plot.bar(stacked=True, figsize=(12, 6))
    ax.set_ylim(0, 100)
    save_plot(
        ax,
        "E11 - Target position distribution",
        "Share of decisions (%)",
        figures / "action_distribution.png",
        False,
    )
    exposure = 100 * ordered[["mean_target_position", "mean_abs_target_position"]]
    exposure.columns = ["Signed target", "Absolute target"]
    ax = exposure.plot.bar(figsize=(12, 6))
    save_plot(
        ax, "E11 - Target exposure", "Exposure (%)", figures / "target_exposure.png"
    )
    fig, axes = plt.subplots(2, 2, figsize=(12, 8))
    for key, ax in zip(PARAMETERS, axes.flat):
        names = [e for e, change in EXPERIMENTS.items() if not change or key in change]
        subset = ordered.loc[names].sort_values(key)
        labels = [
            f"{int(v):,}" + ("*" if e == "E5d" else "") for e, v in subset[key].items()
        ]
        ax.bar(
            labels, subset["mean_return_pct"], yerr=subset["std_return_pct"], capsize=3
        )
        ax.axhline(0, color="black", linewidth=0.8)
        ax.set_title(key.replace("_", " "))
        ax.set_ylabel("Return (%)")
    fig.suptitle("E11 - Sensitivity by hyperparameter (* E5d)")
    fig.tight_layout()
    fig.savefig(figures / "family_sensitivity.png", dpi=180)
    plt.close(fig)
    fig, axes = plt.subplots(2, 1, figsize=(12, 8))
    for key, ax, title in zip(
        BUDGETS[:2],
        axes,
        ["Optimizer updates", "Sampled transitions (including reuse)"],
    ):
        ordered[key].plot.bar(ax=ax)
        ax.set_title(title)
        ax.ticklabel_format(axis="y", style="plain")
    fig.tight_layout()
    fig.savefig(figures / "optimization_budget.png", dpi=180)
    plt.close(fig)
    if scope == "v4":
        returns = frame.pivot(
            index="experiment", columns="seed", values="return_pct"
        ).reindex(order)
        ax = returns.plot.bar(figsize=(13, 6))
        ax.axhline(
            frame["market_pct"].iloc[0], linestyle="--", color="gray", label="Market"
        )
        ax.legend()
        save_plot(
            ax,
            "E11 - V4 returns by seed",
            "Return (%)",
            figures / "returns_by_seed.png",
        )
    else:
        returns = by_window.pivot(
            index="window", columns="experiment", values="mean_return_pct"
        ).reindex(columns=order)
        ax = returns.plot.bar(figsize=(15, 6))
        save_plot(
            ax,
            "E11 - Mean returns by window",
            "Return (%)",
            figures / "returns_by_window.png",
        )
        fig, ax = plt.subplots(figsize=(13, 6))
        ax.boxplot([frame.loc[frame["experiment"] == e, "return_pct"] for e in order])
        ax.set_xticks(range(1, len(order) + 1), order)
        save_plot(
            ax,
            "E11 - Return distributions",
            "Return (%)",
            figures / "return_distributions.png",
        )
    print("\n===== GLOBAL SUMMARY =====")
    print(overall.to_string(index=False))
    print("\n===== OPTIMIZATION BUDGET =====")
    print(budget.to_string(index=False))
    print(f"\nModels analyzed: {len(frame)}")
    print(f"Scope: {scope}")
    print("E11 ANALYSIS OK")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scope", choices=["v4", "all"], default="v4")
    analyze(parser.parse_args().scope)


if __name__ == "__main__":
    main()

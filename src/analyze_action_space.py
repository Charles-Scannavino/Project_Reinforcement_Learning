"""E10: compare position sets on internal windows, without retraining."""

import argparse
import json
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd
import torch

matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
SEEDS = (42, 43, 44)
WINDOWS = {
    "V1": ("2026-04-17", "2026-05-17", 719),
    "V2": ("2026-05-17", "2026-06-17", 743),
    "V3": ("2026-06-17", "2026-07-17", 719),
    "V4": ("2026-07-17", "2026-08-17", 743),
}
HISTORICAL = [-1, 0, 0.5, 1, 2]
EXPERIMENTS = {
    "E5d": HISTORICAL,
    "E10a": [-1, 0, 1],
    "E10b": [0, 0.5, 1],
    "E10c": [-1, -0.5, 0, 0.5, 1],
    "E10d": [-1, -0.5, 0, 0.25, 0.5, 0.75, 1],
}
ORDER = list(EXPERIMENTS)
POSITIONS = sorted({p for values in EXPERIMENTS.values() for p in values})
COMMON = {
    "algorithm": "ddqn",
    "feature_set": "base",
    "gamma": 0.99,
    "lr": 0.0001,
    "hidden_size": 128,
    "batch_size": 64,
    "buffer_size": 50000,
    "target_update_freq": 250,
    "learning_starts": 1000,
    "train_freq": 4,
    "epsilon_decay_steps": 40000,
    "epsilon_min": 0.10,
    "steps": 80000,
    "device": "cpu",
    "train_start": "2025-08-17",
}


def run_name(window, experiment, seed):
    if window == "V4":
        if experiment == "E5d":
            return f"E5d_exploration_seed{seed}"
        return f"{experiment}_positions_seed{seed}"
    return f"R_{window}_{experiment}_seed{seed}"


def load_run(window, experiment, seed):
    positions = EXPERIMENTS[experiment]
    start, end, steps = WINDOWS[window]
    run = run_name(window, experiment, seed)
    folder = ROOT / "results" / run
    config = json.loads((folder / "config.json").read_text(encoding="utf-8"))
    expected = {
        **COMMON,
        "seed": seed,
        "train_end_exclusive": start,
        "validation_start": start,
        "validation_end_exclusive": end,
    }
    for key, value in expected.items():
        assert config[key] == value, (run, key)
    assert config.get("window", "V4") == window, run
    assert config.get("positions", HISTORICAL) == positions, run
    assert config.get("replay", "uniform") == "uniform", run
    assert config.get("turnover_penalty", 0) == 0, run
    training = pd.read_csv(folder / "training.csv")
    last = training.iloc[-1]
    assert last["global_step"] == 80000 and last["updates"] == 19751, run
    assert np.isclose(last["epsilon"], 0.1), run
    losses = training["mean_loss"].dropna()
    assert len(losses) and np.isfinite(losses).all(), run
    assert np.isfinite(last["mean_loss"]), run
    validation = pd.read_csv(folder / "validation.csv")
    ref = pd.read_csv(
        ROOT / "results" / run_name(window, "E5d", seed) / "validation.csv"
    ).set_index("agent")
    assert len(validation) == 5, run
    assert set(validation["agent"]) == {
        "DDQN",
        "Random",
        "BuyAndHold",
        "Cash",
        "Short",
    }, run
    for _, row in validation.iterrows():
        name = row["agent"]
        matched = name in {"DDQN", "Random"}
        active = positions if matched else HISTORICAL
        if experiment != "E5d":
            assert json.loads(row["action_positions"]) == active, run
            assert row["action_scope"] == ("matched" if matched else "historical"), run
        assert row["seed"] == seed and row["steps"] == steps, run
        assert row["truncated"] and not row["terminated"], run
        counts = [row[f"action_{i}_count"] for i in range(len(active))]
        assert np.isfinite(counts).all(), run
        assert all(c >= 0 and c == int(c) for c in counts), run
        assert sum(counts) == steps, run
        for i in range(len(active), max(5, len(positions))):
            assert pd.isna(row.get(f"action_{i}_count")), run
        for key in (
            "portfolio_return",
            "market_return",
            "excess_return",
            "total_reward",
        ):
            assert np.isfinite(row[key]), (run, key)
        assert 0 <= row["action_changes"] <= steps, run
        assert np.isclose(row["market_return"], ref.loc["DDQN", "market_return"]), run
        if not matched:
            for key in (
                "portfolio_return",
                "market_return",
                "excess_return",
                "total_reward",
                "action_changes",
                "steps",
            ):
                assert np.isclose(row[key], ref.loc[name, key], atol=1e-10, rtol=0), (
                    run,
                    name,
                    key,
                )
            for i in range(5):
                key = f"action_{i}_count"
                assert row[key] == ref.loc[name, key], (run, name, key)
    weights = torch.load(
        ROOT / "models" / run / "dqn.pt", map_location="cpu", weights_only=True
    )
    assert all(torch.isfinite(v).all() for v in weights.values()), run
    parameters = sum(v.numel() for v in weights.values())
    assert parameters == 17536 + 129 * len(positions), run
    agent = validation.loc[validation["agent"] == "DDQN"].iloc[0]
    random = validation.loc[validation["agent"] == "Random"].iloc[0]
    counts = [int(agent[f"action_{i}_count"]) for i in range(len(positions))]
    result = {
        "window": window,
        "experiment": experiment,
        "seed": seed,
        "run": run,
        "positions": json.dumps(positions),
        "n_actions": len(positions),
        "parameters": parameters,
        "steps": steps,
        "return_pct": 100 * agent["portfolio_return"],
        "market_pct": 100 * agent["market_return"],
        "excess_pct": 100 * agent["excess_return"],
        "random_pct": 100 * random["portfolio_return"],
        "action_changes": int(agent["action_changes"]),
        "action_change_rate_pct": 100 * agent["action_changes"] / steps,
        "mean_target_position": float(np.dot(positions, counts) / steps),
        "mean_abs_target_position": float(np.dot(np.abs(positions), counts) / steps),
        "training_reward": training["total_reward"].sum(),
        "final_loss": last["mean_loss"],
    }
    distribution = [
        {
            "window": window,
            "experiment": experiment,
            "seed": seed,
            "position": p,
            "available": p in positions,
            "count": counts[positions.index(p)] if p in positions else np.nan,
            "steps": steps,
        }
        for p in POSITIONS
    ]
    print(f"VALIDATED: {run}")
    return result, distribution


def summarize(frame, keys):
    return (
        frame.groupby(keys)
        .agg(
            runs=("seed", "size"),
            n_actions=("n_actions", "first"),
            mean_return_pct=("return_pct", "mean"),
            std_return_pct=("return_pct", "std"),
            worst_return_pct=("return_pct", "min"),
            best_return_pct=("return_pct", "max"),
            mean_excess_pct=("excess_pct", "mean"),
            mean_random_pct=("random_pct", "mean"),
            mean_gain_vs_e5d=("gain_vs_e5d", "mean"),
            mean_action_changes=("action_changes", "mean"),
            mean_action_change_rate_pct=("action_change_rate_pct", "mean"),
            mean_target_position=("mean_target_position", "mean"),
            mean_abs_target_position=("mean_abs_target_position", "mean"),
            positive_runs=("positive", "sum"),
            market_wins=("market_win", "sum"),
            e5d_wins=("e5d_win", "sum"),
            random_wins=("random_win", "sum"),
        )
        .reset_index()
    )


def action_summary(actions, keys):
    result = actions.groupby([*keys, "position"], as_index=False).agg(
        available=("available", "first"),
        count=("count", lambda x: x.sum(min_count=1)),
        steps=("steps", "sum"),
    )
    result["pct"] = 100 * result["count"] / result["steps"]
    assert np.allclose(result.groupby(keys)["pct"].sum(), 100)
    return result


def save(fig, ax, folder, name, ylabel, title, zero=False):
    ax.set_ylabel(ylabel)
    ax.set_title(title)
    if zero:
        ax.axhline(0, color="black", linewidth=0.7)
    ax.grid(axis="y", alpha=0.2)
    fig.tight_layout()
    fig.savefig(folder / name, dpi=200)
    plt.close(fig)


def plots(frame, summary, by_window, actions, folder, scope):
    g = summary.set_index("experiment").loc[ORDER]
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.bar(ORDER, g["mean_return_pct"], yerr=g["std_return_pct"], capsize=4)
    save(
        fig,
        ax,
        folder,
        "mean_returns.png",
        "Return (%)",
        "Mean return +/- one SD",
        True,
    )
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.bar(ORDER, g["mean_gain_vs_e5d"])
    save(
        fig,
        ax,
        folder,
        "paired_gains.png",
        "Percentage points",
        "Paired gain vs E5d",
        True,
    )
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.bar(ORDER, g["mean_action_change_rate_pct"])
    save(
        fig, ax, folder, "action_changes.png", "Changes (%)", "Mean action change rate"
    )
    fig, ax = plt.subplots(figsize=(9, 5))
    a = actions.pivot(index="experiment", columns="position", values="pct").reindex(
        ORDER
    )
    a.fillna(0).plot.bar(stacked=True, ax=ax, width=0.8)
    ax.set_ylim(0, 100)
    ax.legend(title="Target position", bbox_to_anchor=(1.02, 1), loc="upper left")
    save(
        fig,
        ax,
        folder,
        "action_distribution.png",
        "Decisions (%)",
        "Target positions (unavailable and unused: see CSV)",
    )
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.bar(ORDER, 100 * g["mean_target_position"], label="Signed target")
    ax.scatter(
        ORDER, 100 * g["mean_abs_target_position"], marker="D", label="Absolute target"
    )
    ax.legend()
    save(
        fig,
        ax,
        folder,
        "target_exposure.png",
        "Target exposure (%)",
        "Mean target exposure",
        True,
    )
    if scope == "v4":
        fig, ax = plt.subplots(figsize=(9, 5))
        frame.pivot(index="experiment", columns="seed", values="return_pct").reindex(
            ORDER
        ).plot.bar(ax=ax)
        ax.axhline(
            frame["market_pct"].iloc[0], linestyle="--", color="grey", label="Market"
        )
        ax.legend()
        save(
            fig,
            ax,
            folder,
            "returns_by_seed.png",
            "Return (%)",
            "V4 returns by seed",
            True,
        )
    else:
        fig, ax = plt.subplots(figsize=(10, 5))
        by_window.pivot(index="window", columns="experiment", values="mean_return_pct")[
            ORDER
        ].plot.bar(ax=ax)
        ax.legend()
        save(
            fig,
            ax,
            folder,
            "returns_by_window.png",
            "Return (%)",
            "Mean returns by window",
            True,
        )
        fig, ax = plt.subplots(figsize=(8, 5))
        ax.boxplot([frame.loc[frame["experiment"] == e, "return_pct"] for e in ORDER])
        ax.set_xticks(range(1, len(ORDER) + 1), ORDER)
        save(
            fig,
            ax,
            folder,
            "return_distributions.png",
            "Return (%)",
            "Returns across windows and seeds",
            True,
        )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scope", choices=["v4", "all"], default="v4")
    args = parser.parse_args()
    windows = ["V4"] if args.scope == "v4" else list(WINDOWS)
    suffix = "action_space_v4" if args.scope == "v4" else "action_space_robustness"
    output = ROOT / "results" / suffix
    figures = ROOT / "figures" / suffix
    if output.exists() or figures.exists():
        raise FileExistsError(f"Output already exists: {output} or {figures}")
    rows, distributions = [], []
    for w in windows:
        for e in EXPERIMENTS:
            for seed in SEEDS:
                row, distribution = load_run(w, e, seed)
                rows.append(row)
                distributions.extend(distribution)
    frame = pd.DataFrame(rows)
    assert len(frame) == 15 * len(windows)
    assert not frame.duplicated(["window", "experiment", "seed"]).any()
    assert frame.groupby(["window", "experiment"]).size().eq(3).all()
    assert frame.groupby("window")["market_pct"].nunique().eq(1).all()
    control = frame.loc[frame["experiment"] == "E5d", ["window", "seed", "return_pct"]]
    frame = frame.merge(
        control.rename(columns={"return_pct": "e5d_return_pct"}),
        on=["window", "seed"],
        validate="many_to_one",
    )
    frame["gain_vs_e5d"] = frame["return_pct"] - frame["e5d_return_pct"]
    frame["positive"] = frame["return_pct"] > 0
    frame["market_win"] = frame["return_pct"] > frame["market_pct"]
    frame["e5d_win"] = frame["gain_vs_e5d"] > 0
    frame["random_win"] = frame["return_pct"] > frame["random_pct"]
    global_summary = summarize(frame, ["experiment"])
    by_window = summarize(frame, ["window", "experiment"])
    paired = frame.pivot(
        index=["window", "seed"], columns="experiment", values="gain_vs_e5d"
    )[ORDER]
    actions = pd.DataFrame(distributions)
    global_actions = action_summary(actions, ["experiment"])
    window_actions = action_summary(actions, ["window", "experiment"])
    # All source validation completes before any outputs are written.
    output.mkdir(parents=True)
    figures.mkdir(parents=True)
    for name, data in {
        "comparison.csv": frame,
        "summary_global.csv": global_summary,
        "summary_by_window.csv": by_window,
        "action_distribution.csv": actions,
        "action_summary_global.csv": global_actions,
        "action_summary_by_window.csv": window_actions,
    }.items():
        data.to_csv(output / name, index=False)
    paired.to_csv(output / "paired_gains.csv")
    plots(frame, global_summary, by_window, global_actions, figures, args.scope)
    print(global_summary.to_string(index=False))
    print(f"Models analyzed: {len(frame)}")
    print(f"Scope: {args.scope}")
    print("E10 ANALYSIS OK")


if __name__ == "__main__":
    main()

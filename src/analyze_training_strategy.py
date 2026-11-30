"""Analyze E13 campaign A without changing historical artifacts."""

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
BUDGETS = {
    "E5d": 80000,
    "E13a": 80000,
    "E13b": 80000,
    "E13c": 40000,
    "E13d": 160000,
    "E13e": 320000,
    "E13f": 80000,
    "E13g": 80000,
    "E13h": 80000,
}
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
    "lr": 0.0001,
    "gamma": 0.99,
    "hidden_size": 128,
    "buffer_size": 50000,
    "batch_size": 64,
    "target_update_freq": 250,
    "train_freq": 4,
    "epsilon_decay_steps": 40000,
    "epsilon_min": 0.10,
    "learning_starts": 1000,
}
OPTIONAL = {
    "bootstrap_on_truncation": False,
    "initial_position": "0",
    "loss": "mse",
    "huber_delta": 1.0,
    "grad_clip": None,
    "layer_norm": False,
    "eval_freq": 0,
    "turnover_penalty": 0.0,
    "replay": "uniform",
    "normalize_obs": False,
}
OVERRIDES = {
    "E13a": {"bootstrap_on_truncation": True},
    "E13b": {"initial_position": "random"},
    "E13f": {"loss": "huber"},
    "E13g": {"grad_clip": 1.0},
    "E13h": {"layer_norm": True},
}
COUNTS = [f"action_{i}_count" for i in range(5)]
POSITIONS = np.array([-1.0, 0.0, 0.5, 1.0, 2.0])


def run_name(window, experiment, seed):
    if window == "V4":
        kind = "exploration" if experiment == "E5d" else "strategy"
        return f"{experiment}_{kind}_seed{seed}"
    return f"R_{window}_{experiment}_seed{seed}"


def check_config(config, window, experiment, seed):
    start, end, _ = WINDOWS[window]
    required = {
        **COMMON,
        "seed": seed,
        "steps": BUDGETS[experiment],
        "train_start": "2025-08-17",
        "train_end_exclusive": start,
        "validation_start": start,
        "validation_end_exclusive": end,
    }
    for key, value in required.items():
        assert config[key] == value, (key, config[key], value)
    assert config.get("window", "V4") == window
    for key, value in {**OPTIONAL, **OVERRIDES.get(experiment, {})}.items():
        assert config.get(key, OPTIONAL[key]) == value, (key, config, value)


def compare_history(old, new):
    try:
        pd.testing.assert_frame_equal(
            old, new[old.columns], check_exact=False, rtol=1e-10, atol=1e-12
        )
    except (AssertionError, KeyError):
        return False
    return True


def load_weights(run):
    return torch.load(
        ROOT / "models" / run / "dqn.pt", map_location="cpu", weights_only=True
    )


def check_weights(weights, experiment):
    expected = 18693 if experiment == "E13h" else 18181
    assert sum(p.numel() for p in weights.values()) == expected
    assert all(torch.isfinite(p).all() for p in weights.values())
    return expected


def clipping_comparison(window, seed, weights, history):
    reference = run_name(window, "E5d", seed)
    old = load_weights(reference)
    assert old.keys() == weights.keys()
    same = all(torch.equal(old[k], weights[k]) for k in old)
    difference = max((old[k] - weights[k]).abs().max().item() for k in old)
    old_history = pd.read_csv(ROOT / "results" / reference / "training.csv")
    print(
        f"Clipping {window} seed{seed}: weights_exact={same}, max_diff={difference:g}"
    )
    return {
        "clipping_weights_exact": same,
        "clipping_max_weight_difference": difference,
        "clipping_training_match": compare_history(old_history, history),
    }


def load_run(window, experiment, seed):
    run = run_name(window, experiment, seed)
    folder = ROOT / "results" / run
    config = json.loads((folder / "config.json").read_text(encoding="utf-8"))
    check_config(config, window, experiment, seed)
    history = pd.read_csv(folder / "training.csv")
    validation = pd.read_csv(folder / "validation.csv")
    weights = load_weights(run)
    parameters = check_weights(weights, experiment)
    steps = BUDGETS[experiment]
    updates = (steps - 1000) // 4 + 1
    assert history.iloc[-1]["global_step"] == steps, run
    assert history.iloc[-1]["updates"] == updates, run
    assert len(validation) == 5, run
    assert set(validation["agent"]) == {
        "DDQN",
        "Random",
        "BuyAndHold",
        "Cash",
        "Short",
    }, run
    assert (validation["seed"] == seed).all(), run
    row = validation.loc[validation["agent"] == "DDQN"].iloc[0]
    decisions = WINDOWS[window][2]
    assert row["steps"] == decisions, run
    raw_counts = row[COUNTS].to_numpy(dtype=float)
    assert np.isfinite(raw_counts).all(), run
    assert (raw_counts >= 0).all(), run
    assert (raw_counts == np.floor(raw_counts)).all(), run
    assert raw_counts.sum() == decisions, run
    assert np.isfinite(row["portfolio_return"]), run
    result = {
        "window": window,
        "experiment": experiment,
        "seed": seed,
        "run": run,
        "training_steps": steps,
        "updates": updates,
        "parameters": parameters,
        "return_pct": 100 * row["portfolio_return"],
        "market_pct": 100 * row["market_return"],
        "validation_steps": decisions,
        "action_changes": int(row["action_changes"]),
        "action_rate_pct": 100 * row["action_changes"] / decisions,
        "mean_target_position": float(raw_counts @ POSITIONS / decisions),
        "mean_abs_target_position": float(raw_counts @ np.abs(POSITIONS) / decisions),
        **dict(zip(COUNTS, raw_counts.astype(int), strict=True)),
    }
    if "exact_portfolio_return" in row.index:
        result["exact_return_pct"] = 100 * row["exact_portfolio_return"]
    if experiment == "E13g":
        result.update(clipping_comparison(window, seed, weights, history))
    return result


def summarize(frame, keys):
    return (
        frame.groupby(keys, sort=True)
        .agg(
            runs=("return_pct", "size"),
            mean_return_pct=("return_pct", "mean"),
            std_return_pct=("return_pct", "std"),
            worst_return_pct=("return_pct", "min"),
            best_return_pct=("return_pct", "max"),
            mean_gain_vs_e5d=("gain_vs_e5d_pp", "mean"),
            positive_runs=("positive", "sum"),
            market_wins=("market_win", "sum"),
            e5d_wins=("e5d_win", "sum"),
            mean_action_rate_pct=("action_rate_pct", "mean"),
        )
        .reset_index()
    )


def action_summary(frame, keys):
    out = (
        frame.groupby(keys)[["validation_steps", "action_changes", *COUNTS]]
        .sum()
        .reset_index()
    )
    for i, count in enumerate(COUNTS):
        out[f"action_{i}_pct"] = 100 * out[count] / out["validation_steps"]
    out["mean_target_position"] = (
        out[COUNTS].to_numpy() @ POSITIONS / out["validation_steps"]
    )
    out["mean_abs_target_position"] = (
        out[COUNTS].to_numpy() @ np.abs(POSITIONS) / out["validation_steps"]
    )
    return out


def create_tables(frame):
    baseline = frame.loc[frame.experiment == "E5d", ["window", "seed", "return_pct"]]
    frame = frame.merge(
        baseline.rename(columns={"return_pct": "e5d_return_pct"}),
        on=["window", "seed"],
        validate="many_to_one",
    )
    frame["gain_vs_e5d_pp"] = frame.return_pct - frame.e5d_return_pct
    frame["positive"] = frame.return_pct > 0
    frame["market_win"] = frame.return_pct > frame.market_pct
    frame["e5d_win"] = frame.gain_vs_e5d_pp > 0
    paired = frame.pivot(
        index="experiment", columns=["window", "seed"], values="gain_vs_e5d_pp"
    )
    paired.columns = [f"{window}_seed{seed}_gain_pp" for window, seed in paired.columns]
    paired["mean_gain_pp"] = paired.mean(axis=1)
    budget = (
        frame.groupby("experiment")
        .agg(
            runs=("seed", "size"),
            steps_per_run=("training_steps", "first"),
            total_steps=("training_steps", "sum"),
            total_updates=("updates", "sum"),
            parameters=("parameters", "first"),
        )
        .reset_index()
    )
    return {
        "comparison": frame,
        "summary_global": summarize(frame, ["experiment"]),
        "summary_by_window": summarize(frame, ["window", "experiment"]),
        "paired_gains": paired.reset_index(),
        "action_summary_global": action_summary(frame, ["experiment"]),
        "action_summary_by_window": action_summary(frame, ["window", "experiment"]),
        "optimization_budget": budget,
    }


def save_plot(ax, path, title, ylabel):
    ax.set_title(title)
    ax.set_ylabel(ylabel)
    ax.tick_params(axis="x", labelrotation=0)
    ax.grid(axis="y", alpha=0.25)
    ax.figure.tight_layout()
    ax.figure.savefig(path, dpi=160)
    plt.close(ax.figure)


def bar(series, path, title, ylabel, yerr=None):
    ax = series.plot.bar(
        figsize=(10, 5), yerr=yerr, capsize=3 if yerr is not None else 0
    )
    ax.axhline(0, color="black", linewidth=0.8)
    save_plot(ax, path, title, ylabel)


def create_plots(tables, directory, scope):
    summary = tables["summary_global"].set_index("experiment")
    bar(
        summary.mean_return_pct,
        directory / "mean_returns.png",
        "Mean validation return (SD across runs)",
        "Return (%)",
        summary.std_return_pct,
    )
    bar(
        summary.mean_gain_vs_e5d,
        directory / "paired_gains.png",
        "Paired gains vs E5d",
        "Percentage points",
    )
    bar(
        summary.mean_action_rate_pct,
        directory / "action_changes.png",
        "Action change frequency",
        "% of decisions",
    )
    actions = tables["action_summary_global"].set_index("experiment")
    ax = actions[[f"action_{i}_pct" for i in range(5)]].plot.bar(
        stacked=True, figsize=(10, 5)
    )
    ax.legend(
        ["Short -100%", "Cash", "Long 50%", "Long 100%", "Long 200%"],
        loc="upper center",
        bbox_to_anchor=(0.5, -0.14),
        ncol=3,
    )
    save_plot(
        ax,
        directory / "action_distribution.png",
        "Pooled action distribution",
        "% of decisions",
    )
    ax = actions[["mean_target_position", "mean_abs_target_position"]].plot.bar(
        figsize=(10, 5)
    )
    save_plot(
        ax,
        directory / "target_exposure.png",
        "Target exposure (not realized exposure)",
        "Position multiplier",
    )
    budgets = tables["optimization_budget"].set_index("experiment")
    series = summary.loc[["E13c", "E5d", "E13d", "E13e"], "mean_return_pct"]
    series.index = budgets.loc[series.index, "steps_per_run"].astype(str)
    ax = series.plot.line(marker="o", figsize=(9, 5))
    save_plot(
        ax,
        directory / "budget_returns.png",
        "Learning budget vs mean return",
        "Return (%)",
    )
    frame = tables["comparison"]
    if scope == "v4":
        ax = frame.pivot(
            index="experiment", columns="seed", values="return_pct"
        ).plot.bar(figsize=(11, 5))
        save_plot(
            ax, directory / "returns_by_seed.png", "V4 return by seed", "Return (%)"
        )
    else:
        ax = (
            tables["summary_by_window"]
            .pivot(index="experiment", columns="window", values="mean_return_pct")
            .plot.bar(figsize=(11, 5))
        )
        save_plot(
            ax,
            directory / "returns_by_window.png",
            "Mean return by window",
            "Return (%)",
        )
        ax = frame.boxplot(column="return_pct", by="experiment", figsize=(10, 5))
        ax.figure.suptitle("")
        save_plot(
            ax,
            directory / "return_distributions.png",
            "Return distributions",
            "Return (%)",
        )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scope", choices=("v4", "all"), required=True)
    scope = parser.parse_args().scope
    windows = ("V4",) if scope == "v4" else tuple(WINDOWS)
    suffix = "v4" if scope == "v4" else "robustness"
    results = ROOT / "results" / f"training_strategy_{suffix}"
    figures = ROOT / "figures" / f"training_strategy_{suffix}"
    assert not results.exists(), results
    assert not figures.exists(), figures
    frame = pd.DataFrame(
        [
            load_run(window, experiment, seed)
            for window in windows
            for experiment in BUDGETS
            for seed in SEEDS
        ]
    )
    new = frame.loc[frame.experiment != "E5d"]
    assert len(frame) == 27 * len(windows)
    assert len(new) == 24 * len(windows)
    assert new.training_steps.sum() == 2760000 * len(windows)
    assert new.updates.sum() == 684024 * len(windows)
    assert frame.validation_steps.sum() == sum(WINDOWS[w][2] * 27 for w in windows)
    tables = create_tables(frame)
    results.mkdir(parents=True)
    figures.mkdir(parents=True)
    for name, table in tables.items():
        table.to_csv(results / f"{name}.csv", index=False)
    create_plots(tables, figures, scope)
    print(
        tables["summary_global"]
        .sort_values("mean_return_pct", ascending=False)
        .to_string(index=False)
    )
    print(tables["paired_gains"].to_string(index=False))
    print(f"Models analyzed: {len(frame)}")
    print(f"New E13 training steps: {new.training_steps.sum()}")
    print(f"New E13 optimizer updates: {new.updates.sum()}")
    print(f"Validation decisions: {frame.validation_steps.sum()}")
    print("E13 ANALYSIS OK")


if __name__ == "__main__":
    main()

"""Compare causal E12 observation sets on internal chronological windows."""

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
EXPERIMENTS = {
    "E5d": ("base", 7),
    "E12a": ("e12_returns", 10),
    "E12b": ("e12_trend", 11),
    "E12c": ("e12_rsi", 9),
    "E12d": ("e12_volatility", 11),
    "E12e": ("e12_macd", 10),
    "E12f": ("e12_volume", 10),
    "E12g": ("e12_candles", 11),
    "E12h": ("e12_combined", 30),
    "E12m": ("e12_momentum", 10),
}
COMMON = {
    "algorithm": "ddqn",
    "steps": 80000,
    "device": "cpu",
    "hidden_size": 128,
    "lr": 0.0001,
    "gamma": 0.99,
    "buffer_size": 50000,
    "batch_size": 64,
    "target_update_freq": 250,
    "train_freq": 4,
    "learning_starts": 1000,
    "epsilon_decay_steps": 40000,
    "epsilon_min": 0.1,
    "train_start": "2025-08-17",
}
POSITIONS = np.array([-1, 0, 0.5, 1, 2])
COUNTS = [f"action_{i}_count" for i in range(5)]
BASELINES = ["Random", "BuyAndHold", "Cash", "Short"]
METRICS = ["portfolio_return", "market_return", "excess_return", "total_reward"]


def run_name(window, experiment, seed):
    if window == "V4":
        kind = "exploration" if experiment == "E5d" else "features"
        return f"{experiment}_{kind}_seed{seed}"
    return f"R_{window}_{experiment}_seed{seed}"


def load_run(window, experiment, seed):
    """Check every input and return one DDQN validation record."""
    run = run_name(window, experiment, seed)
    folder = ROOT / "results" / run
    config = json.loads((folder / "config.json").read_text(encoding="utf-8"))
    feature, dimension = EXPERIMENTS[experiment]
    start, end, steps = WINDOWS[window]
    expected = {
        **COMMON,
        "seed": seed,
        "feature_set": feature,
        "train_end_exclusive": start,
        "validation_start": start,
        "validation_end_exclusive": end,
    }
    for key, value in expected.items():
        assert config[key] == value, (run, key, config[key], value)
    assert config.get("window", "V4") == window, run
    assert config.get("turnover_penalty", 0) == 0, run
    assert config.get("replay", "uniform") == "uniform", run
    assert config.get("positions", POSITIONS.tolist()) == POSITIONS.tolist(), run
    training = pd.read_csv(folder / "training.csv")
    validation = pd.read_csv(folder / "validation.csv")
    last = training.iloc[-1]
    assert last["global_step"] == 80000, run
    assert last["updates"] == 19751, run
    assert np.isclose(last["epsilon"], 0.1), run
    assert training["episode_steps"].sum() == 80000, run
    assert np.isfinite(last["mean_loss"]), run
    assert len(validation) == 5, run
    assert set(validation["agent"]) == {"DDQN", *BASELINES}, run
    assert validation["seed"].eq(seed).all(), run
    assert validation["steps"].eq(steps).all(), run
    assert np.isfinite(validation[METRICS].to_numpy()).all(), run
    counts = validation[COUNTS].to_numpy()
    assert (counts >= 0).all(), run
    assert (counts == np.floor(counts)).all(), run
    assert (counts.sum(axis=1) == steps).all(), run
    assert validation["action_changes"].between(0, steps).all(), run
    np.testing.assert_allclose(
        validation["portfolio_return"] - validation["market_return"],
        validation["excess_return"],
        atol=0.000151,
        rtol=0,
    )
    ref = ROOT / "results" / run_name(window, "E5d", seed) / "validation.csv"
    reference = pd.read_csv(ref)
    cols = [*METRICS, "steps", "action_changes", "terminated", "truncated", *COUNTS]
    actual = validation.set_index("agent").loc[BASELINES, cols]
    control = reference.set_index("agent").loc[BASELINES, cols]
    pd.testing.assert_frame_equal(
        actual, control, check_exact=False, rtol=1e-8, atol=1e-10
    )
    weights = torch.load(
        ROOT / "models" / run / "dqn.pt", map_location="cpu", weights_only=True
    )
    assert all(torch.isfinite(value).all() for value in weights.values()), run
    parameters = sum(value.numel() for value in weights.values())
    assert parameters == 128 * dimension + 17285, run
    assert sorted(tuple(v.shape) for v in weights.values()) == sorted(
        [(128, dimension), (128,), (128, 128), (128,), (5, 128), (5,)]
    ), run
    row = validation.loc[validation["agent"] == "DDQN"].iloc[0].to_dict()
    actions = np.array([row[k] for k in COUNTS], dtype=float)
    return {
        "window": window,
        "experiment": experiment,
        "run": run,
        **row,
        "feature_set": feature,
        "state_dim": dimension,
        "parameters": parameters,
        "updates": int(last["updates"]),
        "return_pct": 100 * row["portfolio_return"],
        "market_pct": 100 * row["market_return"],
        "excess_pct": 100 * row["excess_return"],
        "action_change_rate_pct": 100 * row["action_changes"] / steps,
        "mean_target_position": actions.dot(POSITIONS) / steps,
        "mean_abs_target_position": actions.dot(abs(POSITIONS)) / steps,
        "training_reward": training["total_reward"].sum(),
        "final_loss": last["mean_loss"],
        "random_pct": 100
        * validation.loc[validation["agent"] == "Random", "portfolio_return"].iloc[0],
    }


def summarize(frame, keys):
    return (
        frame.groupby(keys, sort=False)
        .agg(
            runs=("return_pct", "size"),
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
            mean_target_position=("mean_target_position", "mean"),
            mean_abs_target_position=("mean_abs_target_position", "mean"),
            mean_final_loss=("final_loss", "mean"),
            state_dim=("state_dim", "first"),
            parameters=("parameters", "first"),
            feature_set=("feature_set", "first"),
        )
        .reset_index()
    )


def action_summary(frame, keys):
    out = frame.groupby(keys, sort=False)[["steps", *COUNTS]].sum().reset_index()
    for i, key in enumerate(COUNTS):
        out[f"action_{i}_pct"] = 100 * out[key] / out["steps"]
    assert out[COUNTS].sum(axis=1).eq(out["steps"]).all()
    return out


def build_tables(frame):
    assert not frame.duplicated(["window", "experiment", "seed"]).any()
    assert frame.groupby(["window", "experiment"]).size().eq(3).all()
    control = frame.loc[frame.experiment == "E5d", ["window", "seed", "return_pct"]]
    frame = frame.merge(
        control.rename(columns={"return_pct": "e5d_return_pct"}),
        on=["window", "seed"],
        validate="many_to_one",
    )
    frame["gain_vs_e5d"] = frame.return_pct - frame.e5d_return_pct
    frame["positive"] = frame.return_pct > 0
    frame["market_win"] = frame.return_pct > frame.market_pct
    frame["e5d_win"] = frame.gain_vs_e5d > 1e-10
    frame["random_win"] = frame.return_pct > frame.random_pct
    paired = frame.pivot(
        index="experiment", columns=["window", "seed"], values="gain_vs_e5d"
    )
    paired.columns = [f"{window}_seed{seed}" for window, seed in paired.columns]
    paired["mean_gain_vs_e5d"] = paired.mean(axis=1)
    return {
        "comparison": frame,
        "summary_global": summarize(frame, ["experiment"]).sort_values(
            "mean_return_pct", ascending=False
        ),
        "summary_by_window": summarize(frame, ["window", "experiment"]),
        "paired_gains": paired.reset_index(),
        "action_summary_global": action_summary(frame, ["experiment"]),
        "action_summary_by_window": action_summary(frame, ["window", "experiment"]),
        "architecture": frame[
            ["experiment", "feature_set", "state_dim", "parameters"]
        ].drop_duplicates(),
    }


def plot_tables(tables, directory, scope):
    frame = tables["comparison"]
    order = list(EXPERIMENTS)
    summary = tables["summary_global"].set_index("experiment").loc[order]
    actions = tables["action_summary_global"].set_index("experiment").loc[order]
    suffix = "V4" if scope == "v4" else "V1-V4"

    def save(ax, name, ylabel, title, zero=False):
        ax.set_title(f"{title} ({suffix})")
        ax.set_ylabel(ylabel)
        ax.set_xlabel("Configuration")
        if zero:
            ax.axhline(0, color="black", linewidth=0.7)
        ax.grid(axis="y", alpha=0.2)
        ax.figure.tight_layout()
        ax.figure.savefig(directory / f"{name}.png", dpi=160)
        plt.close(ax.figure)

    ax = summary.mean_return_pct.plot.bar(
        yerr=summary.std_return_pct, figsize=(11, 5), capsize=3
    )
    save(ax, "mean_returns", "Return (%)", "Mean return and sample SD", True)
    ax = summary.mean_gain_vs_e5d.plot.bar(figsize=(11, 5))
    save(ax, "paired_gains", "Percentage points", "Paired gains vs E5d", True)
    ax = summary.mean_action_rate.plot.bar(figsize=(11, 5))
    save(ax, "action_changes", "Decisions (%)", "Mean action-change rate")
    shares = actions[[f"action_{i}_pct" for i in range(5)]].copy()
    shares.columns = ["Short 100%", "Cash", "Long 50%", "Long 100%", "Long 200%"]
    ax = shares.plot.bar(stacked=True, figsize=(12, 6), colormap="tab20c")
    ax.legend(ncol=3, fontsize=8)
    save(ax, "action_distribution", "Decisions (%)", "Pooled action distribution")
    exposures = 100 * summary[["mean_target_position", "mean_abs_target_position"]]
    exposures.columns = ["Signed", "Absolute"]
    ax = exposures.plot.bar(figsize=(12, 5))
    save(ax, "target_exposure", "Target exposure (%)", "Mean target exposure", True)
    ax = summary.parameters.plot.bar(figsize=(11, 5))
    save(ax, "network_parameters", "Parameters", "Trainable Q-network parameters")
    if scope == "v4":
        values = frame.pivot(
            index="experiment", columns="seed", values="return_pct"
        ).loc[order]
        ax = values.plot.bar(figsize=(12, 6))
        save(ax, "returns_by_seed", "Return (%)", "Returns by seed", True)
    else:
        values = (
            tables["summary_by_window"]
            .pivot(index="experiment", columns="window", values="mean_return_pct")
            .loc[order]
        )
        ax = values.plot.bar(figsize=(13, 6))
        save(ax, "returns_by_window", "Return (%)", "Mean return by window", True)
        _fig, ax = plt.subplots(figsize=(12, 6))
        ax.boxplot([frame.loc[frame.experiment == x, "return_pct"] for x in order])
        ax.set_xticks(range(1, len(order) + 1), order, rotation=45)
        save(ax, "return_distributions", "Return (%)", "Return distributions", True)


def analyze(scope):
    windows = ("V4",) if scope == "v4" else tuple(WINDOWS)
    label = "v4" if scope == "v4" else "robustness"
    results = ROOT / "results" / f"feature_engineering_{label}"
    figures = ROOT / "figures" / f"feature_engineering_{label}"
    assert not results.exists(), "Output already exists"
    assert not figures.exists(), "Output already exists"
    rows = [load_run(w, e, s) for w in windows for e in EXPERIMENTS for s in SEEDS]
    frame = pd.DataFrame(rows)
    assert len(frame) == 30 * len(windows)
    new = frame.loc[frame.experiment != "E5d"]
    assert len(new) == 27 * len(windows)
    assert new.updates.sum() == 533277 * len(windows)
    assert frame.steps.sum() == 30 * sum(WINDOWS[w][2] for w in windows)
    tables = build_tables(frame)
    results.mkdir(parents=True)
    figures.mkdir(parents=True)
    for name, table in tables.items():
        table.to_csv(results / f"{name}.csv", index=False)
    plot_tables(tables, figures, scope)
    assert len(list(results.glob("*.csv"))) == 7
    assert len(list(figures.glob("*.png"))) == (7 if scope == "v4" else 8)
    print(tables["summary_global"].to_string(index=False))
    print("Models analyzed:", len(frame))
    print("New E12 optimizer updates:", new.updates.sum())
    print("Validation decisions:", frame.steps.sum())
    print("E12 ANALYSIS OK")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scope", choices=["v4", "all"], required=True)
    analyze(parser.parse_args().scope)

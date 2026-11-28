"""Aggregate and verify chronological robustness experiments."""

import json
from pathlib import Path

import numpy as np
import pandas as pd

from src.trading_env import window_dates
from src.train import epsilon_at

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"

CONFIGS = {
    "B0": ("dqn", 0.0001, 0.05),
    "E1": ("ddqn", 0.0001, 0.05),
    "E3c": ("ddqn", 0.0005, 0.05),
    "E5d": ("ddqn", 0.0001, 0.10),
    "E7": ("ddqn", 0.0005, 0.10),
}

STEPS = {
    "V1": 719,
    "V2": 743,
    "V3": 719,
    "V4": 743,
}

BASELINES = ["Random", "BuyAndHold", "Cash", "Short"]

ACTION_COLUMNS = [f"action_{i}_count" for i in range(5)]


def read_config(folder):
    return json.loads((folder / "config.json").read_text())


def check_validation(frame, window, seed, algorithm):
    assert len(frame) == 5
    assert frame["agent"].is_unique

    assert set(frame["agent"]) == {algorithm.upper(), *BASELINES}

    assert (frame["seed"] == seed).all()
    assert (frame["steps"] == STEPS[window]).all()
    assert not frame["terminated"].any()
    assert frame["truncated"].all()

    assert (frame[ACTION_COLUMNS].sum(axis=1) == frame["steps"]).all()

    assert np.isfinite(
        frame[
            [
                "portfolio_return",
                "market_return",
                "excess_return",
                "total_reward",
            ]
        ].to_numpy()
    ).all()

    np.testing.assert_allclose(
        frame["excess_return"],
        frame["portfolio_return"] - frame["market_return"],
        atol=1e-12,
    )

    assert frame["market_return"].nunique() == 1


def read_run(run_id, window, experiment, seed, budget):
    folder = RESULTS / run_id

    algorithm, lr, epsilon = CONFIGS[experiment]

    reference = read_config(RESULTS / f"E1_ddqn_seed{seed}")

    expected = {
        **reference,
        "algorithm": algorithm,
        "feature_set": "base",
        "lr": lr,
        "epsilon_min": epsilon,
        "turnover_penalty": 0.0,
        "steps": budget,
        "window": window,
        **window_dates(window),
    }

    config = read_config(folder)

    assert config == expected, f"Config mismatch: {run_id}"

    history = pd.read_csv(folder / "training.csv")

    assert history.iloc[-1]["global_step"] == budget
    assert history["episode_steps"].sum() == budget

    assert (history["global_step"] == history["episode_steps"].cumsum()).all()

    expected_updates = (budget - 1000) // 4 + 1

    assert history.iloc[-1]["updates"] == expected_updates

    assert np.isclose(
        history.iloc[-1]["epsilon"],
        epsilon_at(budget, epsilon_min=epsilon),
    )

    assert (history["total_turnover_penalty"] == 0).all()

    np.testing.assert_allclose(
        history["total_reward"],
        history["unshaped_reward"],
        atol=1e-12,
        rtol=1e-9,
    )

    frame = pd.read_csv(folder / "validation.csv")

    check_validation(frame, window, seed, algorithm)

    print(f"Verified: {run_id}")

    return frame


def baseline_rows(frame):
    return (
        frame.loc[frame["agent"].isin(BASELINES)]
        .sort_values("agent")
        .reset_index(drop=True)
    )


def main():
    rows = []
    references = {}

    print("===== SMOKE TESTS =====")

    for window in ("V1", "V2", "V3"):
        read_run(
            f"R_{window}_smoke_seed42",
            window,
            "E1",
            42,
            1200,
        )

    read_run(
        "R_V4_control_smoke_seed42",
        "V4",
        "E7",
        42,
        1200,
    )

    original_config = read_config(RESULTS / "E7_smoke_seed42")

    control_config = read_config(RESULTS / "R_V4_control_smoke_seed42")

    assert control_config == {
        **original_config,
        "window": "V4",
    }

    for filename in ("training.csv", "validation.csv"):
        pd.testing.assert_frame_equal(
            pd.read_csv(RESULTS / "E7_smoke_seed42" / filename),
            pd.read_csv(RESULTS / "R_V4_control_smoke_seed42" / filename),
            check_exact=False,
            rtol=1e-9,
            atol=1e-12,
        )

    print("V4 REGRESSION CHECK OK")

    print("===== FULL TRAINING RUNS =====")

    for window in ("V1", "V2", "V3"):
        for experiment, params in CONFIGS.items():
            for seed in (42, 43, 44):
                frame = read_run(
                    f"R_{window}_{experiment}_seed{seed}",
                    window,
                    experiment,
                    seed,
                    80000,
                )

                row = frame.loc[frame["agent"] == params[0].upper()].iloc[0].to_dict()

                row.update(
                    window=window,
                    experiment=experiment,
                    lr=params[1],
                    epsilon_min=params[2],
                    hidden_size=128,
                    epsilon_decay_steps=40000,
                    turnover_penalty=0.0,
                )

                rows.append(row)

                baseline = baseline_rows(frame)
                key = (window, seed)

                if key in references:
                    pd.testing.assert_frame_equal(
                        references[key],
                        baseline,
                        check_exact=False,
                        rtol=1e-9,
                        atol=1e-12,
                    )
                else:
                    references[key] = baseline

    assert len(rows) == 45

    print("===== HISTORICAL V4 RESULTS =====")

    previous = pd.read_csv(RESULTS / "B0_E1_E2_E3_E4_E5_E6_E7_comparison.csv")

    assert len(previous) == 57

    previous = previous.loc[previous["experiment"].isin(CONFIGS)].copy()

    assert len(previous) == 15

    previous["window"] = "V4"

    assert (previous["steps"] == 743).all()
    assert not previous["terminated"].any()
    assert previous["truncated"].all()

    historical_runs = {
        "B0": "B0_cpu",
        "E1": "E1_ddqn",
        "E3c": "E3c_lr",
        "E5d": "E5d_exploration",
        "E7": "E7_combination",
    }

    for experiment, prefix in historical_runs.items():
        for seed in (42, 43, 44):
            frame = pd.read_csv(RESULTS / f"{prefix}_seed{seed}" / "validation.csv")

            algorithm = CONFIGS[experiment][0].upper()

            historical = frame.loc[frame["agent"] == algorithm].reset_index(drop=True)

            selected = previous.loc[
                (previous["experiment"] == experiment) & (previous["seed"] == seed)
            ].reset_index(drop=True)

            assert len(historical) == len(selected) == 1

            pd.testing.assert_frame_equal(
                historical,
                selected[historical.columns],
                check_dtype=False,
                check_exact=False,
                rtol=1e-9,
                atol=1e-12,
            )

    for seed in (42, 43, 44):
        frame = pd.read_csv(RESULTS / f"E7_combination_seed{seed}" / "validation.csv")

        check_validation(frame, "V4", seed, "ddqn")

        references[("V4", seed)] = baseline_rows(frame)

    results = pd.concat(
        [pd.DataFrame(rows), previous],
        ignore_index=True,
    )

    assert len(results) == 60

    assert not results.duplicated(["window", "experiment", "seed"]).any()

    assert (results.groupby(["experiment", "window"]).size() == 3).all()

    baselines = pd.concat(
        [
            frame.assign(window=window, seed=seed)
            for (window, seed), frame in references.items()
        ],
        ignore_index=True,
    )

    assert len(baselines) == 48

    assert not baselines.duplicated(["window", "agent", "seed"]).any()

    all_results = pd.concat(
        [
            results.assign(strategy=results["experiment"]),
            baselines.assign(strategy=baselines["agent"]),
        ],
        ignore_index=True,
    )

    assert len(all_results) == 108

    assert (all_results.groupby(["strategy", "window"]).size() == 3).all()

    assert (all_results.groupby("window")["market_return"].nunique() == 1).all()

    by_window = all_results.groupby(["strategy", "window"]).agg(
        mean_return=("portfolio_return", "mean"),
        std_return=("portfolio_return", "std"),
        mean_excess=("excess_return", "mean"),
        mean_changes=("action_changes", "mean"),
    )

    ranking = all_results.groupby("strategy").agg(
        mean_return=("portfolio_return", "mean"),
        std_return=("portfolio_return", "std"),
        worst_return=("portfolio_return", "min"),
        best_return=("portfolio_return", "max"),
        mean_excess=("excess_return", "mean"),
        mean_changes=("action_changes", "mean"),
        positive_count=(
            "portfolio_return",
            lambda x: (x > 0).sum(),
        ),
        beat_market_count=(
            "excess_return",
            lambda x: (x > 0).sum(),
        ),
        observations=("portfolio_return", "size"),
    )

    ranking["std_window_means"] = by_window["mean_return"].groupby("strategy").std()

    ranking = ranking.sort_values("mean_return", ascending=False)

    results.to_csv(RESULTS / "R_comparison.csv", index=False)

    baselines.to_csv(RESULTS / "R_baselines.csv", index=False)

    by_window.to_csv(RESULTS / "R_by_window.csv")

    ranking.to_csv(RESULTS / "R_ranking.csv")

    print("===== WINDOW RETURNS (%) =====")

    print((by_window["mean_return"].unstack() * 100).round(4).to_string())

    print("===== GLOBAL ROBUSTNESS RANKING =====")

    display = ranking.copy()

    for column in (
        "mean_return",
        "std_return",
        "worst_return",
        "best_return",
        "mean_excess",
        "std_window_means",
    ):
        display[column] *= 100

    print(display.round(4).to_string())

    print("Learning evaluations:", len(results))
    print("Baseline evaluations:", len(baselines))
    print("Total evaluations:", len(all_results))

    print("ROBUSTNESS COMPARISON OK")


if __name__ == "__main__":
    main()

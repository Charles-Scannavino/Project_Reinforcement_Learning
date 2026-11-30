"""Aggregate and verify chronological robustness experiments across V1-V4."""

from __future__ import annotations

import argparse
import logging
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from src.rl_trading.experiments import (
    ACTION_COLUMNS_5,
    BASELINES,
    RESULTS,
    ROOT,
    SEEDS,
    VALIDATION_NUMERIC_METRICS,
    WINDOWS,
    add_output_args,
    check_output_target,
    read_json,
    require,
    require_allclose,
    require_frames_close,
)
from src.trading_env import window_dates
from src.train import epsilon_at

logger = logging.getLogger(__name__)

CONFIGS: dict[str, tuple[str, float, float]] = {
    "B0": ("dqn", 0.0001, 0.05),
    "E1": ("ddqn", 0.0001, 0.05),
    "E3c": ("ddqn", 0.0005, 0.05),
    "E5d": ("ddqn", 0.0001, 0.10),
    "E7": ("ddqn", 0.0005, 0.10),
}

STEPS: dict[str, int] = {window: spec[2] for window, spec in WINDOWS.items()}
ACTION_COLUMNS: list[str] = list(ACTION_COLUMNS_5)
HISTORICAL_RUNS: dict[str, str] = {
    "B0": "B0_cpu",
    "E1": "E1_ddqn",
    "E3c": "E3c_lr",
    "E5d": "E5d_exploration",
    "E7": "E7_combination",
}
OUTPUT_FILES: tuple[str, ...] = (
    "R_comparison.csv",
    "R_baselines.csv",
    "R_by_window.csv",
    "R_ranking.csv",
)


def read_config(folder: Path) -> dict[str, Any]:
    """Load ``config.json`` from a run results directory."""
    return read_json(folder / "config.json")


def check_validation(
    frame: pd.DataFrame,
    window: str,
    seed: int,
    algorithm: str,
) -> None:
    """Validate completeness, finiteness, and excess returns in ``validation.csv``."""
    require(len(frame) == 5, f"Expected 5 validation rows for {window}/seed{seed}")
    require(bool(frame["agent"].is_unique), "Duplicate agent rows in validation.csv")
    require(
        set(frame["agent"]) == {algorithm.upper(), *BASELINES},
        f"Unexpected agent set for {window}/seed{seed}",
    )
    require(bool((frame["seed"] == seed).all()), "Validation seed mismatch")
    require(bool((frame["steps"] == STEPS[window]).all()), "Validation steps mismatch")
    require(not bool(frame["terminated"].any()), "Unexpected early termination")
    require(bool(frame["truncated"].all()), "Expected horizon truncation")
    require(
        bool((frame[ACTION_COLUMNS].sum(axis=1) == frame["steps"]).all()),
        "Action counts do not sum to episode steps",
    )
    require(
        bool(np.isfinite(frame[list(VALIDATION_NUMERIC_METRICS)].to_numpy()).all()),
        "Non-finite validation metrics",
    )
    require_allclose(
        frame["excess_return"],
        frame["portfolio_return"] - frame["market_return"],
        atol=1e-12,
        rtol=0.0,
        message="Excess return does not equal portfolio_return - market_return",
    )
    require(int(frame["market_return"].nunique()) == 1, "Inconsistent market_return")


def read_run(
    run_id: str,
    window: str,
    experiment: str,
    seed: int,
    budget: int,
) -> pd.DataFrame:
    """Verify config, training log, and validation log for one robustness run."""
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
    require(config == expected, f"Config mismatch: {run_id}")

    history = pd.read_csv(folder / "training.csv")
    require(
        int(history.iloc[-1]["global_step"]) == budget,
        f"Step budget mismatch: {run_id}",
    )
    require(
        int(history["episode_steps"].sum()) == budget,
        f"Episode step sum mismatch: {run_id}",
    )
    require(
        bool((history["global_step"] == history["episode_steps"].cumsum()).all()),
        f"Non-cumulative global_step: {run_id}",
    )
    expected_updates = (budget - 1000) // 4 + 1
    require(
        int(history.iloc[-1]["updates"]) == expected_updates,
        f"Update count mismatch: {run_id}",
    )
    require(
        bool(
            np.isclose(
                history.iloc[-1]["epsilon"],
                epsilon_at(budget, epsilon_min=epsilon),
            )
        ),
        f"Epsilon schedule mismatch: {run_id}",
    )
    require(
        bool((history["total_turnover_penalty"] == 0).all()),
        f"Unexpected non-zero turnover penalty: {run_id}",
    )
    require_allclose(
        history["total_reward"],
        history["unshaped_reward"],
        atol=1e-12,
        rtol=1e-9,
        message=f"Shaped vs unshaped reward mismatch: {run_id}",
    )

    frame = pd.read_csv(folder / "validation.csv")
    check_validation(frame, window, seed, algorithm)
    print(f"Verified: {run_id}")
    return frame


def baseline_rows(frame: pd.DataFrame) -> pd.DataFrame:
    """Extract deterministically sorted baseline rows from a validation table."""
    return (
        frame.loc[frame["agent"].isin(BASELINES)]
        .sort_values("agent")
        .reset_index(drop=True)
    )


def verify_smoke_runs() -> None:
    """Verify optional historical smoke runs and V4 regression control if present."""
    print("===== SMOKE TESTS =====")
    smoke_folders = [
        RESULTS / "R_V1_smoke_seed42",
        RESULTS / "R_V2_smoke_seed42",
        RESULTS / "R_V3_smoke_seed42",
        RESULTS / "R_V4_control_smoke_seed42",
        RESULTS / "E7_smoke_seed42",
    ]
    missing = [folder for folder in smoke_folders if not folder.is_dir()]
    if missing:
        logger.warning(
            "Skipping smoke verification; missing directories: %s",
            ", ".join(str(path) for path in missing),
        )
        print("SMOKE CHECK SKIPPED (smoke directories absent)")
        return

    for window in ("V1", "V2", "V3"):
        read_run(f"R_{window}_smoke_seed42", window, "E1", 42, 1200)
    read_run("R_V4_control_smoke_seed42", "V4", "E7", 42, 1200)

    original_config = read_config(RESULTS / "E7_smoke_seed42")
    control_config = read_config(RESULTS / "R_V4_control_smoke_seed42")
    require(
        control_config == {**original_config, "window": "V4"},
        "V4 smoke control config regression mismatch",
    )
    for filename in ("training.csv", "validation.csv"):
        require_frames_close(
            pd.read_csv(RESULTS / "E7_smoke_seed42" / filename),
            pd.read_csv(RESULTS / "R_V4_control_smoke_seed42" / filename),
            atol=1e-12,
            rtol=1e-9,
            context=f"V4 smoke regression ({filename})",
        )
    print("V4 REGRESSION CHECK OK")


def _load_v1_v3_runs() -> tuple[
    list[dict[str, Any]], dict[tuple[str, int], pd.DataFrame]
]:
    """Load and validate all 45 V1-V3 robustness runs and baseline references."""
    rows: list[dict[str, Any]] = []
    references: dict[tuple[str, int], pd.DataFrame] = {}

    for window in ("V1", "V2", "V3"):
        for experiment, params in CONFIGS.items():
            for seed in SEEDS:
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
                    require_frames_close(
                        references[key],
                        baseline,
                        atol=1e-12,
                        rtol=1e-9,
                        context=(
                            f"Baseline invariance ({window}, seed={seed}, {experiment})"
                        ),
                    )
                else:
                    references[key] = baseline

    require(len(rows) == 45, f"Expected 45 V1-V3 rows, got {len(rows)}")
    return rows, references


def _load_historical_v4_runs(
    references: dict[tuple[str, int], pd.DataFrame],
) -> pd.DataFrame:
    """Validate and extract the 15 historical V4 rows matching the robustness subset."""
    previous = pd.read_csv(RESULTS / "B0_E1_E2_E3_E4_E5_E6_E7_comparison.csv")
    require(len(previous) == 57, f"Expected 57 historical V4 rows, got {len(previous)}")

    previous = previous.loc[previous["experiment"].isin(CONFIGS)].copy()
    require(len(previous) == 15, f"Expected 15 matched V4 rows, got {len(previous)}")
    previous["window"] = "V4"
    require(bool((previous["steps"] == 743).all()), "Unexpected V4 step count")
    require(not bool(previous["terminated"].any()), "Unexpected V4 termination")
    require(bool(previous["truncated"].all()), "Expected V4 truncation")

    for experiment, prefix in HISTORICAL_RUNS.items():
        algorithm = CONFIGS[experiment][0].upper()
        for seed in SEEDS:
            frame = pd.read_csv(RESULTS / f"{prefix}_seed{seed}" / "validation.csv")
            historical = frame.loc[frame["agent"] == algorithm].reset_index(drop=True)
            selected = previous.loc[
                (previous["experiment"] == experiment) & (previous["seed"] == seed)
            ].reset_index(drop=True)
            require(
                len(historical) == len(selected) == 1,
                f"Historical V4 mismatch for {experiment}/seed{seed}",
            )
            require_frames_close(
                historical,
                selected[historical.columns],
                atol=1e-12,
                rtol=1e-9,
                context=f"Historical V4 validation ({experiment}, seed={seed})",
            )

    for seed in SEEDS:
        frame = pd.read_csv(RESULTS / f"E7_combination_seed{seed}" / "validation.csv")
        check_validation(frame, "V4", seed, "ddqn")
        references[("V4", seed)] = baseline_rows(frame)

    return previous


def main(argv: Sequence[str] | None = None) -> Path:
    """Aggregate V1-V4 robustness experiments and write R_*.csv outputs safely."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--check-smoke",
        action="store_true",
        help=(
            "Also verify historical *_smoke_* runs and the V4 smoke regression control."
        ),
    )
    add_output_args(parser)
    args = parser.parse_args(argv)

    dest_dir = args.output_dir or RESULTS
    for filename in OUTPUT_FILES:
        check_output_target(dest_dir / filename, overwrite=args.overwrite)

    if args.check_smoke:
        verify_smoke_runs()

    print("===== FULL TRAINING RUNS =====")
    rows, references = _load_v1_v3_runs()

    print("===== HISTORICAL V4 RESULTS =====")
    previous = _load_historical_v4_runs(references)

    results = pd.concat([pd.DataFrame(rows), previous], ignore_index=True)
    require(len(results) == 60, f"Expected 60 RL robustness rows, got {len(results)}")
    require(
        not bool(results.duplicated(["window", "experiment", "seed"]).any()),
        "Duplicate robustness rows detected",
    )
    require(
        bool((results.groupby(["experiment", "window"]).size() == 3).all()),
        "Expected 3 seeds per (experiment, window)",
    )

    baselines = pd.concat(
        [
            frame.assign(window=window, seed=seed)
            for (window, seed), frame in references.items()
        ],
        ignore_index=True,
    )
    require(len(baselines) == 48, f"Expected 48 baseline rows, got {len(baselines)}")
    require(
        not bool(baselines.duplicated(["window", "agent", "seed"]).any()),
        "Duplicate baseline rows detected",
    )

    all_results = pd.concat(
        [
            results.assign(strategy=results["experiment"]),
            baselines.assign(strategy=baselines["agent"]),
        ],
        ignore_index=True,
    )
    require(
        len(all_results) == 108, f"Expected 108 combined rows, got {len(all_results)}"
    )
    require(
        bool((all_results.groupby(["strategy", "window"]).size() == 3).all()),
        "Expected 3 seeds per (strategy, window)",
    )
    require(
        bool((all_results.groupby("window")["market_return"].nunique() == 1).all()),
        "Inconsistent market return across strategies in a window",
    )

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
        positive_count=("portfolio_return", lambda s: int((s > 0).sum())),
        beat_market_count=("excess_return", lambda s: int((s > 0).sum())),
        observations=("portfolio_return", "size"),
    )
    ranking["std_window_means"] = by_window["mean_return"].groupby("strategy").std()
    ranking = ranking.sort_values("mean_return", ascending=False)

    dest_dir.mkdir(parents=True, exist_ok=True)
    results.to_csv(dest_dir / "R_comparison.csv", index=False)
    baselines.to_csv(dest_dir / "R_baselines.csv", index=False)
    by_window.to_csv(dest_dir / "R_by_window.csv")
    ranking.to_csv(dest_dir / "R_ranking.csv")

    logger.info("Robustness tables written to %s", dest_dir)
    print("===== WINDOW RETURNS (%) =====")
    print((by_window["mean_return"].unstack() * 100.0).round(4).to_string())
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
        display[column] *= 100.0
    print(display.round(4).to_string())
    print("Learning evaluations:", len(results))
    print("Baseline evaluations:", len(baselines))
    print("Total evaluations:", len(all_results))
    print("ROBUSTNESS COMPARISON OK")
    return dest_dir


__all__ = [
    "ACTION_COLUMNS",
    "BASELINES",
    "CONFIGS",
    "RESULTS",
    "ROOT",
    "STEPS",
    "baseline_rows",
    "check_validation",
    "main",
    "read_config",
    "read_run",
    "verify_smoke_runs",
]


if __name__ == "__main__":
    main()

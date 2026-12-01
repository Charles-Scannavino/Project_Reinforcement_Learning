"""E14 factorial experiments on internal validation windows."""

import argparse
import hashlib
from pathlib import Path
from time import perf_counter

import numpy as np
import pandas as pd
import torch

from src import train
from src.agents.dqn import DoubleDQNAgent
from src.rl_trading.io import write_json
from src.run_checkpoint_experiment import make_args
from src.trading_env import (
    _make_env,
    load_window_data,
    window_dates,
)
from src.validation import evaluate_validation

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "results/combined_optimization"
CUTOFF = pd.Timestamp("2026-08-17", tz="UTC")

PROTECTED = (
    "results/final/dqn.pt",
    "results/final/config.json",
    "results/final/training.csv",
    "results/final/model_sha256.txt",
    "results/final/evaluation_smoke.csv",
    "eval/evaluation_results.csv",
)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def protected_hashes():
    return {name: digest(ROOT / name) for name in PROTECTED}


def build_args(row):
    args = make_args(
        row["window"],
        int(row["seed"]),
        False,
    )

    args.run_id = row["run_id"]
    args.eval_freq = 0

    for key in (
        "gamma",
        "lr",
        "epsilon_min",
        "turnover_penalty",
    ):
        setattr(args, key, float(row[key]))

    for key in (
        "target_update_freq",
        "hidden_size",
        "buffer_size",
        "batch_size",
        "learning_starts",
        "train_freq",
        "epsilon_decay_steps",
        "steps",
    ):
        setattr(args, key, int(row[key]))

    args.feature_set = row["feature_set"]

    positions = [float(value) for value in row["positions"].split(",")]

    args.positions = row["positions"]

    return args, positions


def load_frames(row):
    window = row["window"]
    features = row["feature_set"]

    training = load_window_data(
        "train",
        feature_set=features,
        window=window,
    )

    validation = load_window_data(
        "validation",
        feature_set=features,
        window=window,
    )

    dates = window_dates(window)

    end = pd.to_datetime(
        dates["validation_start"],
        utc=True,
    )

    start = (
        end - pd.DateOffset(months=6)
        if int(row["factor_E"])
        else pd.to_datetime(
            dates["train_start"],
            utc=True,
        )
    )

    training = training.loc[(training.index >= start) & (training.index < end)].copy()

    expected = pd.date_range(
        start,
        end,
        freq="h",
        inclusive="left",
    )

    assert training.index.equals(expected)
    assert training.index[-1] < validation.index[0]
    assert validation.index[-1] < CUTOFF

    columns = [col for col in training.columns if col.startswith("feature_")]

    assert columns

    for frame in (training, validation):
        assert np.isfinite(frame[columns].to_numpy(dtype=float)).all()

    return training, validation, start, end


def run(row):
    started = perf_counter()

    args, positions = build_args(row)

    seed = int(row["seed"])

    plan = train.validate_args(
        args,
        final_training=False,
    )

    training, validation, start, end = load_frames(row)

    train._seed_everything(
        seed,
        "cpu",
        deterministic_cuda=False,
    )

    output, model_dir = train._prepare_output_dirs(args)

    config = train.build_config(
        args,
        plan,
        final_training=False,
    )

    config.update(
        {
            "experiment": row["experiment"],
            "training_mode": row["training_mode"],
            "train_start": start.isoformat(),
            "train_end_exclusive": end.isoformat(),
            "train_observations": len(training),
            "validation_observations": len(validation),
            "factor_code": row["experiment"].split("_")[1],
        }
    )

    write_json(output / "config.json", config)

    print(
        f"START {args.run_id} "
        f"| candles={len(training)} "
        f"| features={args.feature_set} "
        f"| positions={positions}",
        flush=True,
    )

    env = _make_env(
        training,
        positions=positions,
    )

    try:
        agent = DoubleDQNAgent(
            state_size=env.observation_space.shape[0],
            n_actions=env.action_space.n,
            seed=seed,
            device="cpu",
            **plan.agent_config,
            **plan.agent_v2_kwargs,
        )

        train.train_loop(
            args,
            env,
            agent,
            plan,
            output=output,
            model_dir=model_dir,
            final_training=False,
        )

    finally:
        env.close()

    assert agent.updates == plan.updates_budget

    model_path = model_dir / "dqn.pt"

    torch.save(
        agent.q_network.state_dict(),
        model_path,
    )

    metrics = evaluate_validation(
        agent,
        seed=seed,
        window=row["window"],
        feature_set=row["feature_set"],
        positions=positions,
    )

    assert np.isfinite(metrics["exact_portfolio_return"])

    if not metrics["terminated"]:
        assert metrics["steps"] == len(validation) - 1

    result = {
        **row,
        "source": "new",
        "train_start": start.isoformat(),
        "train_end_exclusive": end.isoformat(),
        "train_observations": len(training),
        "validation_observations": len(validation),
        "training_steps": int(args.steps),
        "updates": agent.updates,
        "sha256": digest(model_path),
        "elapsed_seconds": perf_counter() - started,
        **metrics,
    }

    pd.DataFrame([result]).to_csv(
        output / "validation.csv",
        index=False,
    )

    print(
        f"OK {args.run_id} "
        f"| return={metrics['exact_portfolio_return']:.4%} "
        f"| seconds={result['elapsed_seconds']:.2f}",
        flush=True,
    )

    return result


def compare_weights(new_path, old_path):
    new = torch.load(
        new_path,
        map_location="cpu",
        weights_only=True,
    )

    old = torch.load(
        old_path,
        map_location="cpu",
        weights_only=True,
    )

    return new.keys() == old.keys() and all(
        torch.equal(new[key], old[key]) for key in new
    )


def run_controls(plan, audit):
    controls = plan.loc[
        (plan["historical_candidate"] != "")
        & (plan["window"] == "V4")
        & (plan["seed"] == 42)
    ]

    assert len(controls) == 6

    results = []

    for row in controls.to_dict("records"):
        historical = audit.loc[audit["run_id"] == row["run_id"]]

        assert len(historical) == 1

        historical = historical.iloc[0]

        assert bool(historical["compatible"])

        result = run(row)

        new_model = ROOT / "models" / row["run_id"] / "dqn.pt"

        old_model = ROOT / "models" / historical["historical_run"] / "dqn.pt"

        assert digest(old_model) == historical["sha256"]

        identical = compare_weights(
            new_model,
            old_model,
        )

        old_return = float(historical["return_pct"])
        new_return = 100 * result["exact_portfolio_return"]

        gain = new_return - old_return

        results.append(
            {
                "experiment": row["experiment"],
                "run_id": row["run_id"],
                "historical_run": historical["historical_run"],
                "identical_weights": identical,
                "historical_return_pct": old_return,
                "new_return_pct": new_return,
                "difference_pp": gain,
                "compatible": identical and abs(gain) < 0.0002,
            }
        )

        print(
            f"CONTROL {row['experiment']} "
            f"| identical={identical} "
            f"| difference={gain:+.8f} pp",
            flush=True,
        )

    summary = pd.DataFrame(results)

    summary.to_csv(
        OUTPUT / "reproduction_controls.csv",
        index=False,
    )

    print("\n===== E14 REPRODUCTION CONTROLS =====")
    print(summary.to_string(index=False))

    passed = int(summary["compatible"].sum())

    print(f"\nCONTROLS PASSED: {passed}/6")

    if passed != 6:
        raise RuntimeError("Historical equivalence requires inspection")


def main():
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--controls",
        action="store_true",
        required=True,
    )

    parser.parse_args()

    torch.set_num_threads(1)

    before = protected_hashes()

    plan = pd.read_csv(
        OUTPUT / "experiment_plan.csv",
        keep_default_na=False,
    )

    audit = pd.read_csv(
        OUTPUT / "historical_audit.csv",
    )

    assert len(plan) == 384
    assert len(audit) == 72

    try:
        run_controls(plan, audit)

    finally:
        assert protected_hashes() == before

    print("PROTECTED ARTIFACTS UNCHANGED")
    print("E14 CONTROLS COMPLETED")


if __name__ == "__main__":
    main()

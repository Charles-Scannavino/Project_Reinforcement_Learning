"""E13j: six-month rolling training history."""

import hashlib
from pathlib import Path
from time import perf_counter

import pandas as pd
import torch

from src import train
from src.agents.dqn import DoubleDQNAgent
from src.rl_trading.io import write_json
from src.run_checkpoint_experiment import check_metrics, make_args
from src.trading_env import (
    _make_env,
    load_final_train_data,
    load_window_data,
    window_dates,
)
from src.validation import evaluate_validation

ROOT = Path(__file__).resolve().parents[1]
WINDOWS = ("V1", "V2", "V3", "V4")
SEEDS = (42, 43, 44)

OUTPUT = ROOT / "results" / "history_robustness"


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run(window, seed, data):
    args = make_args(window, seed, False)

    args.run_id = f"E13j_{window}_seed{seed}"
    args.eval_freq = 0

    plan = train.validate_args(args, final_training=False)

    dates = window_dates(window)

    end = pd.Timestamp(dates["validation_start"], tz="UTC")

    start = end - pd.DateOffset(months=6)

    expected_index = pd.date_range(
        start,
        end,
        freq="h",
        inclusive="left",
    )

    training = data.loc[(data.index >= start) & (data.index < end)].copy()

    assert training.index.equals(expected_index)

    validation = load_window_data("validation", window=window)

    assert training.index[-1] < validation.index[0]

    assert validation.index[-1] < pd.Timestamp("2026-08-17", tz="UTC")

    train._seed_everything(seed, "cpu", deterministic_cuda=False)

    output, model_dir = train._prepare_output_dirs(args)

    config = train.build_config(args, plan, final_training=False)

    config.update(
        {
            "experiment": "E13j",
            "training_mode": "rolling_six_months",
            "train_start": start.isoformat(),
            "train_end_exclusive": end.isoformat(),
            "train_observations": len(training),
            "validation_observations": len(validation),
        }
    )

    write_json(output / "config.json", config)

    print(
        f"START {args.run_id} | train={start} -> {end} | candles={len(training)}",
        flush=True,
    )

    started = perf_counter()

    env = _make_env(training)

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
        window=window,
        feature_set="base",
    )

    check_metrics(metrics, len(validation))

    row = {
        "experiment": "E13j",
        "run": args.run_id,
        "window": window,
        "seed": seed,
        "policy": "Last",
        "train_start": start.isoformat(),
        "train_end_exclusive": end.isoformat(),
        "train_observations": len(training),
        "validation_observations": len(validation),
        "training_steps": args.steps,
        "updates": agent.updates,
        "sha256": digest(model_path),
        "elapsed_seconds": perf_counter() - started,
        **metrics,
    }

    pd.DataFrame([row]).to_csv(
        output / "validation.csv",
        index=False,
    )

    print(
        f"OK {args.run_id} "
        f"| return={metrics['exact_portfolio_return']:.4%} "
        f"| seconds={row['elapsed_seconds']:.2f}",
        flush=True,
    )

    return row


def main():
    if OUTPUT.exists():
        raise FileExistsError(OUTPUT)

    protected = [
        ROOT / "results/final/dqn.pt",
        ROOT / "results/final/config.json",
        ROOT / "results/final/training.csv",
        ROOT / "results/final/model_sha256.txt",
        ROOT / "results/final/evaluation_smoke.csv",
        ROOT / "eval/evaluation_results.csv",
    ]

    hashes = {path: digest(path) for path in protected}

    for window in WINDOWS:
        for seed in SEEDS:
            run_id = f"E13j_{window}_seed{seed}"

            for folder in ("models", "results"):
                path = ROOT / folder / run_id

                if path.exists():
                    raise FileExistsError(path)

    data = load_final_train_data()

    torch.set_num_threads(1)

    rows = []
    started = perf_counter()

    for window in WINDOWS:
        for seed in SEEDS:
            rows.append(run(window, seed, data))

            completed = len(rows)
            elapsed = perf_counter() - started

            eta = elapsed / completed * (12 - completed)

            print(
                f"PROGRESS: {completed}/12 "
                f"| {100 * completed / 12:.1f}% "
                f"| elapsed={elapsed:.1f}s "
                f"| ETA={eta:.1f}s",
                flush=True,
            )

    summary = pd.DataFrame(rows)

    assert len(summary) == 12

    assert not summary.duplicated(["window", "seed"]).any()

    assert summary["training_steps"].sum() == 960000

    for path, expected_hash in hashes.items():
        assert digest(path) == expected_hash, path

    OUTPUT.mkdir(parents=True)

    summary.to_csv(
        OUTPUT / "run_summary.csv",
        index=False,
    )

    by_window = summary.groupby("window")["exact_portfolio_return"].agg(
        ["mean", "median", "std", "min", "max"]
    )

    by_window.to_csv(OUTPUT / "summary_by_window.csv")

    overall = summary["exact_portfolio_return"].agg(
        ["mean", "median", "std", "min", "max"]
    )

    overall.to_csv(OUTPUT / "summary_global.csv")

    print("\n===== E13j BY WINDOW =====")
    print(by_window.to_string())

    print("\n===== E13j GLOBAL =====")
    print(overall.to_string())

    print("\nTRAININGS: 12/12")
    print("INTERACTIONS: 960000")
    print("PROTECTED ARTIFACTS UNCHANGED")
    print("E13j COMPLETED")


if __name__ == "__main__":
    main()

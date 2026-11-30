"""E13i: train once, select checkpoints chronologically, evaluate Best and Last."""

from __future__ import annotations

import argparse
import hashlib
import random
import shutil
from contextlib import contextmanager
from pathlib import Path

import numpy as np
import pandas as pd
import torch

from src import train
from src.agents.dqn import DoubleDQNAgent
from src.rl_trading.config import POSITIONS, ROOT, TRAIN_START
from src.rl_trading.io import write_json
from src.trading_env import _make_env, load_final_train_data, load_window_data
from src.validation import evaluate_env, evaluate_validation

# Dates are UTC, right endpoints exclusive. V0 is private to this experiment.
SPECS = {
    "V1": ("2026-03-17", "2026-04-17", "2026-05-17", 5088, 744, 720),
    "V2": ("2026-04-17", "2026-05-17", "2026-06-17", 5832, 720, 744),
    "V3": ("2026-05-17", "2026-06-17", "2026-07-17", 6552, 744, 720),
    "V4": ("2026-06-17", "2026-07-17", "2026-08-17", 7296, 720, 744),
}


def split_frames(data: pd.DataFrame, window: str) -> tuple[pd.DataFrame, ...]:
    """Slice only the validated development year into three disjoint periods."""
    start, end_selection, end, *counts = SPECS[window]
    expected = pd.date_range(
        TRAIN_START, "2026-08-17", freq="h", tz="UTC", inclusive="left"
    )
    if not data.index.equals(expected):
        raise ValueError("Invalid development chronology")
    bounds = (TRAIN_START, start, end_selection, end)
    frames = []
    for left, right, count in zip(bounds[:-1], bounds[1:], counts, strict=True):
        index = pd.date_range(left, right, freq="h", tz="UTC", inclusive="left")
        frame = data.loc[(data.index >= index[0]) & (data.index <= index[-1])].copy()
        if len(frame) != count or not frame.index.equals(index):
            raise ValueError("Invalid E13i period")
        frames.append(frame)
    return tuple(frames)


@contextmanager
def preserve_rng():
    """Restore global CPU RNGs even if an intermediate evaluation fails."""
    py_state = random.getstate()
    np_state = np.random.get_state()
    torch_state = torch.get_rng_state()
    try:
        yield
    finally:
        random.setstate(py_state)
        np.random.set_state(np_state)
        torch.set_rng_state(torch_state)


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def best_row(rows: list[dict]) -> dict:
    """Select maximum exact return, breaking ties by earliest step."""
    if not rows or any(not np.isfinite(r["exact_portfolio_return"]) for r in rows):
        raise ValueError("Missing or non-finite checkpoint scores")
    return max(rows, key=lambda r: (r["exact_portfolio_return"], -r["step"]))


def check_metrics(metrics: dict, candles: int) -> None:
    steps = int(metrics["steps"])
    if not np.isfinite(metrics["exact_portfolio_return"]):
        raise ValueError("Non-finite return")
    if not 0 < steps <= candles - 1:
        raise ValueError("Invalid validation length")
    if not metrics["terminated"] and steps != candles - 1:
        raise ValueError("Unexpected truncated validation")
    if sum(metrics[f"action_{i}_count"] for i in range(5)) != steps:
        raise ValueError("Invalid action counts")


class CheckpointSelector:
    """Save all candidate weights and selection-only scores during training."""

    def __init__(self, selection: pd.DataFrame, seed: int):
        self.selection = selection
        self.seed = seed
        self.rows: list[dict] = []

    def __call__(
        self, args, agent, plan, *, step, best_return, model_dir, output, normalizer
    ) -> float:
        # The runner is deliberately restricted to the historical CPU DDQN.
        if normalizer is not None or args.device != "cpu":
            raise ValueError("Unsupported E13i environment")
        with preserve_rng():
            metrics = evaluate_env(
                agent,
                _make_env(self.selection),
                seed=self.seed,
                active_positions=list(POSITIONS),
            )
        check_metrics(metrics, len(self.selection))
        path = model_dir / f"checkpoint_{step:06d}.pt"
        torch.save(agent.q_network.state_dict(), path)
        row = {
            "step": step,
            "updates": agent.updates,
            "filename": path.name,
            "sha256": sha256(path),
            **metrics,
        }
        self.rows.append(row)
        score = float(row["exact_portfolio_return"])
        if score > best_return:
            shutil.copyfile(path, model_dir / "best_dqn.pt")
            best_return = score
        pd.DataFrame(self.rows).to_csv(output / "checkpoints.csv", index=False)
        print(f"SELECTION step={step} return_pct={100 * score:+.6f}", flush=True)
        return best_return


def make_args(window: str, seed: int, smoke: bool):
    steps, frequency = (2400, 1200) if smoke else (80000, 10000)
    run_id = f"E13i_{window}_seed{seed}"
    if smoke:
        run_id = f"E13i_protocol_smoke_{window}_seed{seed}"
    cli = [
        "--algorithm",
        "ddqn",
        "--feature-set",
        "base",
        "--window",
        window,
        "--seed",
        str(seed),
        "--device",
        "cpu",
        "--steps",
        str(steps),
        "--lr",
        "0.0001",
        "--gamma",
        "0.99",
        "--hidden-size",
        "128",
        "--buffer-size",
        "50000",
        "--batch-size",
        "64",
        "--target-update-freq",
        "250",
        "--train-freq",
        "4",
        "--epsilon-decay-steps",
        "40000",
        "--epsilon-min",
        "0.10",
        "--turnover-penalty",
        "0",
        "--replay",
        "uniform",
        "--eval-freq",
        str(frequency),
        "--run-id",
        run_id,
    ]
    if smoke:
        cli.extend(["--output-dir", str(ROOT / "models" / run_id)])
    return train.build_parser().parse_args(cli)


def run(window: str, seed: int, smoke: bool) -> None:
    args = make_args(window, seed, smoke)
    plan = train.validate_args(args, final_training=False)
    training, selection, validation = split_frames(load_final_train_data(), window)
    pd.testing.assert_frame_equal(
        validation, load_window_data("validation", window=window)
    )
    train._seed_everything(seed, "cpu", deterministic_cuda=False)
    output, model_dir = train._prepare_output_dirs(args)
    config = train.build_config(args, plan, final_training=False)
    start, end_selection, end, *_ = SPECS[window]
    config.update(
        {
            "experiment": "E13i",
            "training_mode": "checkpoint_selection",
            "selection_rule": "max_exact_return_earliest_tie",
            "train_end_exclusive": start,
            "selection_start": start,
            "selection_end_exclusive": end_selection,
            "validation_start": end_selection,
            "validation_end_exclusive": end,
            "train_observations": len(training),
            "selection_observations": len(selection),
            "validation_observations": len(validation),
            "eval_freq": args.eval_freq,
            "smoke": smoke,
        }
    )
    write_json(output / "config.json", config)
    selector = CheckpointSelector(selection, seed)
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
            checkpoint_evaluator=selector,
        )
    finally:
        env.close()
    if agent.updates != plan.updates_budget:
        raise RuntimeError("Wrong update count")
    expected_steps = list(range(args.eval_freq, args.steps + 1, args.eval_freq))
    if [r["step"] for r in selector.rows] != expected_steps:
        raise RuntimeError("Missing checkpoint candidates")
    selected = best_row(selector.rows)
    last = selector.rows[-1]
    if sha256(model_dir / "best_dqn.pt") != selected["sha256"]:
        raise RuntimeError("Wrong selected weights")
    last_weights = torch.load(
        model_dir / last["filename"], map_location="cpu", weights_only=True
    )
    if any(
        not torch.equal(p, last_weights[k])
        for k, p in agent.q_network.state_dict().items()
    ):
        raise RuntimeError("Last checkpoint mismatch")
    shutil.copyfile(model_dir / last["filename"], model_dir / "dqn.pt")
    write_json(
        output / "best_checkpoint.json",
        {
            k: selected[k]
            for k in ("step", "updates", "filename", "sha256", "exact_portfolio_return")
        },
    )
    # Outer validation starts only after selection and the last model are fixed.
    rows = []
    for label, filename, row in (
        ("Best", "best_dqn.pt", selected),
        ("Last", "dqn.pt", last),
    ):
        weights = torch.load(
            model_dir / filename, map_location="cpu", weights_only=True
        )
        agent.q_network.load_state_dict(weights, strict=True)
        metrics = evaluate_validation(
            agent, seed=seed, window=window, feature_set="base"
        )
        check_metrics(metrics, len(validation))
        rows.append(
            {
                "window": window,
                "seed": seed,
                "policy": label,
                "checkpoint_step": row["step"],
                "checkpoint_updates": row["updates"],
                "selection_return": row["exact_portfolio_return"],
                "sha256": row["sha256"],
                **metrics,
            }
        )
    pd.DataFrame(rows).to_csv(output / "validation.csv", index=False)
    print(pd.DataFrame(rows).to_string(index=False), flush=True)
    print(f"E13i RUN OK: {args.run_id}", flush=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--window", required=True, choices=list(SPECS))
    parser.add_argument("--seed", required=True, type=int, choices=[42, 43, 44])
    parser.add_argument("--smoke", action="store_true")
    args = parser.parse_args()
    run(args.window, args.seed, args.smoke)


if __name__ == "__main__":
    main()

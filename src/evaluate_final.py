"""Evaluate the frozen final DDQN using the teacher's function."""

import argparse
import hashlib
import json
import random
from pathlib import Path

import gymnasium as gym
import numpy as np
import pandas as pd
import torch

from src.agents.dqn import DoubleDQNAgent
from src.teacher_evaluator import evaluate_agent
from src.trading_env import (
    BORROW_INTEREST_RATE,
    DATA,
    POSITIONS,
    TRADING_FEES,
    load_window_data,
    prepare_env_data,
)

ROOT = Path(__file__).resolve().parents[1]
FINAL = ROOT / "results" / "final"

MODEL_HASH = "a83a1791aa4244b8d1bbe291243dc65f24bf48e8e655af643559ad5e12cec3a6"

EVALUATION_SEED = 42
NUM_EPISODES = 10

CSV_COLUMNS = [
    "episode",
    "portfolio_return",
    "market_return",
    "excess_return",
    "steps",
    "total_reward",
]


def load_final_agent():
    config = json.loads((FINAL / "config.json").read_text())

    expected = {
        "hidden_size": 128,
        "lr": 0.0001,
        "gamma": 0.99,
        "batch_size": 64,
        "buffer_size": 50000,
        "target_update_freq": 250,
        "algorithm": "ddqn",
        "feature_set": "base",
        "seed": 42,
        "steps": 80000,
        "device": "cpu",
        "learning_starts": 1000,
        "train_freq": 4,
        "epsilon_decay_steps": 40000,
        "epsilon_min": 0.10,
        "turnover_penalty": 0.0,
        "training_mode": "final",
        "train_start": "2025-08-17",
        "train_end_exclusive": "2026-08-17",
        "train_observations": 8760,
    }

    if config != expected:
        raise ValueError("Unexpected final configuration")

    model = FINAL / "dqn.pt"

    actual_hash = hashlib.sha256(model.read_bytes()).hexdigest()

    if actual_hash != MODEL_HASH:
        raise ValueError("Final model hash mismatch")

    weights = torch.load(
        model,
        map_location="cpu",
        weights_only=True,
    )

    if sum(p.numel() for p in weights.values()) != 18181:
        raise ValueError("Unexpected parameter count")

    if not all(torch.isfinite(p).all() for p in weights.values()):
        raise ValueError("Non-finite model weights")

    agent = DoubleDQNAgent(
        state_size=7,
        n_actions=5,
        hidden_size=config["hidden_size"],
        lr=config["lr"],
        gamma=config["gamma"],
        batch_size=config["batch_size"],
        buffer_size=config["buffer_size"],
        target_update_freq=config["target_update_freq"],
        seed=config["seed"],
        device="cpu",
    )

    agent.q_network.load_state_dict(
        weights,
        strict=True,
    )

    agent.q_network.eval()
    agent.q_network.requires_grad_(False)

    return agent


def load_evaluation_data(official=False):
    if official:
        frame = pd.read_pickle(DATA / "evaluation.pkl")

        start = "2026-08-17"
        end = "2026-09-17"

    else:
        frame = load_window_data(
            "validation",
            window="V4",
        )

        start = "2026-07-17"
        end = "2026-08-17"

    expected = pd.date_range(
        start,
        end,
        freq="h",
        tz="UTC",
        inclusive="left",
    )

    if not frame.index.equals(expected):
        raise ValueError("Invalid evaluation chronology")

    if len(frame) != 744:
        raise ValueError("Invalid evaluation size")

    return frame


def make_evaluation_env(frame):
    return gym.make(
        "TradingEnv",
        name="BTCUSD",
        df=prepare_env_data(frame),
        positions=POSITIONS.copy(),
        trading_fees=TRADING_FEES,
        borrow_interest_rate=BORROW_INTEREST_RATE,
        initial_position="random",
        verbose=0,
    )


def check_results(results, num_episodes):
    if list(results.columns) != CSV_COLUMNS:
        raise ValueError("Invalid CSV format")

    if len(results) != num_episodes:
        raise ValueError("Invalid episode count")

    np.testing.assert_array_equal(
        results["episode"],
        np.arange(1, num_episodes + 1),
    )

    if not np.isfinite(results.to_numpy(dtype=float)).all():
        raise ValueError("Non-finite evaluation results")

    if not results["steps"].between(1, 743).all():
        raise ValueError("Invalid episode length")

    np.testing.assert_allclose(
        results["excess_return"],
        results["portfolio_return"] - results["market_return"],
        atol=1e-12,
    )


def run_evaluation(official=False):
    torch.set_num_threads(1)

    agent = load_final_agent()

    frame = load_evaluation_data(official=official)

    random.seed(EVALUATION_SEED)
    np.random.seed(EVALUATION_SEED)
    torch.manual_seed(EVALUATION_SEED)

    env = make_evaluation_env(frame)

    if official:
        folder = ROOT / "eval"
        output = folder / "evaluation_results.csv"
    else:
        folder = FINAL
        output = folder / "evaluation_smoke.csv"

    folder.mkdir(parents=True, exist_ok=True)

    if output.exists():
        env.close()
        raise FileExistsError(output)

    temporary = output.with_suffix(".tmp.csv")

    if temporary.exists():
        env.close()
        raise FileExistsError(temporary)

    env.unwrapped.np_random = np.random.default_rng(EVALUATION_SEED)

    env.action_space.seed(EVALUATION_SEED)

    before = {key: value.clone() for key, value in agent.q_network.state_dict().items()}

    try:
        # The notebook accesses get_metrics directly.
        # The underlying TradingEnv exposes that method.
        results = evaluate_agent(
            agent,
            env.unwrapped,
            num_episodes=NUM_EPISODES,
            max_steps=None,
            render=False,
            csv_path=temporary,
        )

        check_results(
            results,
            NUM_EPISODES,
        )

        for key, value in agent.q_network.state_dict().items():
            if not torch.equal(before[key], value):
                raise RuntimeError("Model weights changed during evaluation")

        pd.testing.assert_frame_equal(
            results,
            pd.read_csv(temporary),
            check_dtype=False,
            check_exact=False,
            atol=1e-12,
            rtol=1e-9,
        )

        temporary.rename(output)

    finally:
        env.close()

    print("\n===== EVALUATION RESULTS =====")
    print(results.to_string(index=False))

    print("\nMean portfolio return:", results["portfolio_return"].mean())

    print("Mean market return:", results["market_return"].mean())

    print("Mean excess return:", results["excess_return"].mean())

    print("Episodes shorter than 743 steps:", (results["steps"] < 743).sum())

    print("Model weights unchanged")
    print("Output:", output)

    print("OFFICIAL EVALUATION OK" if official else "EVALUATION SMOKE CHECK OK")

    return results


def main(argv=None):
    parser = argparse.ArgumentParser()

    group = parser.add_mutually_exclusive_group(required=True)

    group.add_argument(
        "--smoke",
        action="store_true",
    )

    group.add_argument(
        "--official",
        action="store_true",
    )

    args = parser.parse_args(argv)

    run_evaluation(official=args.official)


if __name__ == "__main__":
    main()

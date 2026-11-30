"""Train and validate the initial DQN baseline."""

import argparse
import json
import random
import time
from pathlib import Path

import numpy as np
import pandas as pd
import torch

from src.agents.baselines import (
    BuyAndHoldAgent,
    CashAgent,
    RandomAgent,
    ShortAgent,
)
from src.agents.dqn import DoubleDQNAgent, DQNAgent
from src.agents.per import PrioritizedDoubleDQNAgent
from src.prepare_features import E12_FEATURE_SETS
from src.trading_env import (
    POSITIONS,
    WINDOWS,
    make_env,
    make_final_train_env,
    validate_positions,
    window_dates,
)
from src.validation import evaluate_validation

ROOT = Path(__file__).resolve().parents[1]

CONFIG = {
    "hidden_size": 128,
    "lr": 0.0001,
    "gamma": 0.99,
    "batch_size": 64,
    "buffer_size": 50000,
    "target_update_freq": 250,
}

LEARNING_STARTS = 1000
TRAIN_FREQ = 4
EPSILON_DECAY_STEPS = 40000
EPSILON_MIN = 0.05


def planned_updates(
    steps,
    train_freq,
    batch_size=CONFIG["batch_size"],
):
    if train_freq <= 0 or batch_size <= 0:
        raise ValueError("Invalid update schedule")

    first_step = max(LEARNING_STARTS, batch_size)

    return max(
        0,
        steps // train_freq - (first_step - 1) // train_freq,
    )


def epsilon_at(
    step,
    decay_steps=EPSILON_DECAY_STEPS,
    epsilon_min=EPSILON_MIN,
):
    if step <= LEARNING_STARTS:
        return 1.0

    progress = min(
        (step - LEARNING_STARTS) / decay_steps,
        1.0,
    )

    return 1.0 - (1.0 - epsilon_min) * progress


def parse_positions(value):
    try:
        return validate_positions(value.split(","))
    except ValueError as exc:
        raise ValueError("Invalid positions") from exc


def position_change_penalty(previous_action, action, coefficient, positions=None):
    active_positions = POSITIONS if positions is None else positions
    previous_position = active_positions[previous_action]
    current_position = active_positions[action]

    return coefficient * abs(current_position - previous_position)


def main(argv=None, *, final_training=False):
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--algorithm",
        choices=["dqn", "ddqn"],
        default="dqn",
    )
    parser.add_argument(
        "--feature-set",
        choices=["base", "momentum", *E12_FEATURE_SETS],
        default="base",
    )
    parser.add_argument("--lr", type=float, default=CONFIG["lr"])
    parser.add_argument("--gamma", type=float, default=CONFIG["gamma"])
    parser.add_argument("--buffer-size", type=int, default=CONFIG["buffer_size"])
    parser.add_argument("--batch-size", type=int, default=CONFIG["batch_size"])
    parser.add_argument(
        "--target-update-freq",
        type=int,
        default=CONFIG["target_update_freq"],
    )
    parser.add_argument("--train-freq", type=int, default=TRAIN_FREQ)
    parser.add_argument(
        "--positions", help="Comma-separated target positions; use --positions=-1,0,1"
    )
    parser.add_argument(
        "--hidden-size",
        type=int,
        default=CONFIG["hidden_size"],
    )
    parser.add_argument(
        "--epsilon-decay-steps",
        type=int,
        default=EPSILON_DECAY_STEPS,
    )
    parser.add_argument(
        "--epsilon-min",
        type=float,
        default=EPSILON_MIN,
    )
    parser.add_argument(
        "--turnover-penalty",
        type=float,
        default=0.0,
    )
    parser.add_argument(
        "--window",
        choices=list(WINDOWS),
        default="V4",
    )
    parser.add_argument("--steps", type=int, default=80000)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument(
        "--device",
        choices=["cpu", "cuda"],
        default="cpu",
    )
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--replay", choices=["uniform", "per"], default="uniform")
    parser.add_argument("--per-alpha", type=float, default=0.6)
    parser.add_argument("--per-beta-start", type=float, default=0.4)

    args = parser.parse_args(argv)

    positions = (
        POSITIONS.copy() if args.positions is None else parse_positions(args.positions)
    )
    custom_positions = positions != POSITIONS
    if final_training and custom_positions:
        raise ValueError("Final training requires historical positions")
    position_options = {"positions": positions} if custom_positions else {}

    if not np.isfinite(args.gamma) or not 0 <= args.gamma <= 1:
        raise ValueError("Invalid discount factor")

    if final_training and args.gamma != CONFIG["gamma"]:
        raise ValueError("Final training requires historical gamma")

    if args.replay == "per":
        if final_training or args.algorithm != "ddqn":
            raise ValueError("PER is restricted to exploratory DDQN")
        if not 0 <= args.per_alpha <= 1 or not 0 <= args.per_beta_start <= 1:
            raise ValueError("Invalid PER parameters")

    if final_training and args.feature_set != "base":
        raise ValueError("Final training requires base features")

    if args.window != "V4" and args.feature_set == "momentum":
        raise ValueError("Additional windows require base features")

    if not np.isfinite(args.turnover_penalty) or args.turnover_penalty < 0:
        raise ValueError("Invalid turnover penalty")

    if args.epsilon_decay_steps <= 0:
        raise ValueError("Invalid epsilon decay steps")

    if not np.isfinite(args.epsilon_min) or not (0 <= args.epsilon_min <= 1):
        raise ValueError("Invalid minimum epsilon")

    if not np.isfinite(args.lr) or args.lr <= 0:
        raise ValueError("Invalid learning rate")

    if args.hidden_size <= 0:
        raise ValueError("Invalid hidden size")

    hyperparameters = {
        "buffer_size": args.buffer_size,
        "batch_size": args.batch_size,
        "target_update_freq": args.target_update_freq,
        "train_freq": args.train_freq,
    }

    if any(value <= 0 for value in hyperparameters.values()):
        raise ValueError("Invalid training hyperparameters")

    if args.batch_size > args.buffer_size:
        raise ValueError("Batch size exceeds buffer capacity")

    if final_training:
        historical = {
            "buffer_size": CONFIG["buffer_size"],
            "batch_size": CONFIG["batch_size"],
            "target_update_freq": CONFIG["target_update_freq"],
            "train_freq": TRAIN_FREQ,
        }

        if hyperparameters != historical:
            raise ValueError("Final training requires historical hyperparameters")

    updates_budget = planned_updates(
        args.steps,
        args.train_freq,
        args.batch_size,
    )

    if updates_budget < 1:
        raise ValueError("Training budget permits no optimizer updates")

    agent_config = {
        **CONFIG,
        "lr": args.lr,
        "gamma": args.gamma,
        "hidden_size": args.hidden_size,
        "buffer_size": args.buffer_size,
        "batch_size": args.batch_size,
        "target_update_freq": args.target_update_freq,
    }

    if args.steps <= LEARNING_STARTS:
        raise ValueError("Training budget is too small")

    if args.device == "cuda" and not torch.cuda.is_available():
        raise RuntimeError("CUDA unavailable")

    random.seed(args.seed)
    np.random.seed(args.seed)
    torch.manual_seed(args.seed)

    if args.device == "cuda":
        torch.cuda.manual_seed_all(args.seed)

    torch.set_num_threads(1)

    output = ROOT / "results" / args.run_id
    model_dir = ROOT / "models" / args.run_id

    if output.exists() or model_dir.exists():
        raise FileExistsError("Run ID already exists")

    output.mkdir(parents=True)
    model_dir.mkdir(parents=True)

    config = {
        **agent_config,
        "algorithm": args.algorithm,
        "feature_set": args.feature_set,
        "seed": args.seed,
        "steps": args.steps,
        "device": args.device,
        "learning_starts": LEARNING_STARTS,
        "train_freq": args.train_freq,
        "epsilon_decay_steps": args.epsilon_decay_steps,
        "epsilon_min": args.epsilon_min,
        "turnover_penalty": args.turnover_penalty,
        **(
            {
                "training_mode": "final",
                "train_start": "2025-08-17",
                "train_end_exclusive": "2026-08-17",
                "train_observations": 8760,
            }
            if final_training
            else {
                "window": args.window,
                **window_dates(args.window),
            }
        ),
    }

    if custom_positions:
        config["positions"] = positions

    per_config = {}
    if args.replay == "per":
        per_config = {
            "per_alpha": args.per_alpha,
            "per_beta_start": args.per_beta_start,
            "per_beta_end": 1.0,
            "per_updates": updates_budget,
        }
        config.update({"replay": "per", **per_config})

    (output / "config.json").write_text(
        json.dumps(config, indent=2),
        encoding="utf-8",
    )

    if final_training:
        env = make_final_train_env()
    else:
        env = make_env(
            "train",
            feature_set=args.feature_set,
            window=args.window,
            **position_options,
        )

    agent_class = DoubleDQNAgent if args.algorithm == "ddqn" else DQNAgent

    if args.replay == "per":
        agent_class = PrioritizedDoubleDQNAgent

    agent = agent_class(
        state_size=env.observation_space.shape[0],
        n_actions=env.action_space.n,
        seed=args.seed,
        device=args.device,
        **agent_config,
        **per_config,
    )

    history = []
    episode = 1
    episode_reward = 0.0
    episode_unshaped_reward = 0.0
    episode_penalty = 0.0
    previous_action = positions.index(0)
    episode_steps = 0
    episode_losses = []

    start = time.perf_counter()

    print(f"===== {args.algorithm.upper()} TRAINING =====", flush=True)
    print("Run:", args.run_id, flush=True)
    print("Device:", args.device, flush=True)
    print("Seed:", args.seed, flush=True)
    print("Budget:", args.steps, flush=True)

    try:
        state, _ = env.reset(seed=args.seed)
        env.action_space.seed(args.seed)

        for step in range(1, args.steps + 1):
            epsilon = epsilon_at(
                step,
                decay_steps=args.epsilon_decay_steps,
                epsilon_min=args.epsilon_min,
            )

            action = agent.choose_action(state, epsilon)

            next_state, reward, terminated, truncated, _ = env.step(action)

            if not np.isfinite(reward):
                raise RuntimeError("Non-finite training reward")

            if not np.isfinite(next_state).all():
                raise RuntimeError("Non-finite observation")

            raw_reward = float(reward)

            penalty = position_change_penalty(
                previous_action,
                action,
                args.turnover_penalty,
                positions=positions,
            )

            reward = raw_reward - penalty

            if not np.isfinite(reward):
                raise RuntimeError("Non-finite shaped reward")

            previous_action = action

            episode_unshaped_reward += raw_reward
            episode_penalty += penalty

            done = terminated or truncated

            agent.buffer.add(
                state,
                action,
                reward,
                next_state,
                done,
            )

            if step >= LEARNING_STARTS and step % args.train_freq == 0:
                loss = agent.train_step()

                if loss is not None:
                    episode_losses.append(loss)

            state = next_state
            episode_reward += reward
            episode_steps += 1

            if done or step == args.steps:
                row = {
                    "episode": episode,
                    "global_step": step,
                    "episode_steps": episode_steps,
                    "total_reward": float(episode_reward),
                    "unshaped_reward": float(episode_unshaped_reward),
                    "total_turnover_penalty": float(episode_penalty),
                    "mean_loss": (
                        float(np.mean(episode_losses)) if episode_losses else None
                    ),
                    "epsilon": epsilon,
                    "updates": agent.updates,
                    "completed": done,
                    "terminated": terminated,
                    "truncated": truncated,
                }

                history.append(row)

                pd.DataFrame(history).to_csv(
                    output / "training.csv",
                    index=False,
                )

                print(
                    f"Episode {episode} | "
                    f"Step {step}/{args.steps} | "
                    f"Reward {episode_reward:.6f} | "
                    f"Epsilon {epsilon:.3f}",
                    flush=True,
                )

                if step < args.steps:
                    episode += 1
                    episode_reward = 0.0
                    episode_unshaped_reward = 0.0
                    episode_penalty = 0.0
                    previous_action = positions.index(0)
                    episode_steps = 0
                    episode_losses = []

                    state, _ = env.reset(seed=args.seed + episode - 1)

            elif step % 1000 == 0:
                print(
                    f"Step {step}/{args.steps} | "
                    f"Epsilon {epsilon:.3f} | "
                    f"Updates {agent.updates}",
                    flush=True,
                )

    finally:
        env.close()

    if agent.updates != updates_budget:
        raise RuntimeError(
            f"Unexpected optimizer updates: {agent.updates} != {updates_budget}"
        )

    elapsed = time.perf_counter() - start

    torch.save(
        agent.q_network.state_dict(),
        model_dir / "dqn.pt",
    )

    if final_training:
        print("Training seconds:", round(elapsed, 2))
        print("Optimizer updates:", agent.updates)
        print("Model:", model_dir / "dqn.pt")
        print("FINAL TRAINING OK")
        return

    agents = {
        ("DDQN" if args.algorithm == "ddqn" else "DQN"): agent,
        "Random": RandomAgent(n_actions=len(positions), seed=args.seed),
        "BuyAndHold": BuyAndHoldAgent(),
        "Cash": CashAgent(),
        "Short": ShortAgent(),
    }

    comparisons = []

    print("===== INTERNAL VALIDATION =====", flush=True)

    for name, policy in agents.items():
        # Static benchmarks use the historical environment for comparability.
        matched = name in {"DQN", "DDQN", "Random"}
        options = position_options if matched else {}
        result = evaluate_validation(
            policy,
            seed=args.seed,
            feature_set=args.feature_set,
            window=args.window,
            **options,
        )
        row = {"agent": name, "seed": args.seed, **result}
        if custom_positions:
            row["action_positions"] = json.dumps(positions if matched else POSITIONS)
            row["action_scope"] = "matched" if matched else "historical"
        comparisons.append(row)

    results = pd.DataFrame(comparisons)

    results.to_csv(
        output / "validation.csv",
        index=False,
    )

    print(results.to_string(index=False))
    print("Training seconds:", round(elapsed, 2))
    print("Optimizer updates:", agent.updates)
    print("TRAINING AND VALIDATION OK")


if __name__ == "__main__":
    main()

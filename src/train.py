"""Train and validate DQN, Double DQN, and Prioritized Double DQN trading agents.

Default CLI flags preserve exact historical E1-E11 training dynamics, replay
behavior, and ``config.json`` schemas. Opt-in V2 stabilization and MDP flags
(truncation bootstrapping, Huber loss, gradient clipping, LayerNorm, causal
observation normalization, fixed PER, periodic best-checkpoint evaluation,
and custom output directories) are omitted from ``config.json`` when left at
their historical defaults and rejected whenever ``final_training=True``.
"""

from __future__ import annotations

import argparse
import json
import logging
import random
import shutil
import time
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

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
from src.rl_trading.config import (
    DEFAULT_CONFIG,
    EPSILON_DECAY_STEPS,
    EPSILON_MIN,
    FINAL_TRAIN_END_EXCLUSIVE,
    FINAL_TRAIN_OBSERVATIONS,
    LEARNING_STARTS,
    POSITIONS,
    ROOT,
    TRAIN_FREQ,
    TRAIN_START,
)
from src.rl_trading.io import write_json
from src.trading_env import (
    SUPPORTED_FEATURE_SETS,
    WINDOWS,
    make_env,
    make_final_train_env,
    validate_positions,
    window_dates,
)
from src.validation import evaluate_validation

LOGGER = logging.getLogger(__name__)

# Historical mutable copy kept at module level for test compatibility.
CONFIG: dict[str, Any] = DEFAULT_CONFIG.copy()


@dataclass(frozen=True)
class _RunPlan:
    """Validated training hyperparameters, environment options, and update budget."""

    positions: list[float]
    custom_positions: bool
    position_options: dict[str, Any]
    env_options: dict[str, Any]
    updates_budget: int
    agent_config: dict[str, Any]
    agent_v2_kwargs: dict[str, Any]
    per_config: dict[str, Any]
    v2_config_overrides: dict[str, Any]


def planned_updates(
    steps: int,
    train_freq: int,
    batch_size: int = CONFIG["batch_size"],
) -> int:
    """Return the exact number of optimizer updates scheduled over ``steps`` steps."""
    if train_freq <= 0 or batch_size <= 0:
        raise ValueError("Invalid update schedule")

    first_step = max(LEARNING_STARTS, batch_size)
    return max(0, steps // train_freq - (first_step - 1) // train_freq)


def epsilon_at(
    step: int,
    decay_steps: int = EPSILON_DECAY_STEPS,
    epsilon_min: float = EPSILON_MIN,
) -> float:
    """Linearly decay epsilon from 1.0 after warm-up to ``epsilon_min``."""
    if step <= LEARNING_STARTS:
        return 1.0

    progress = min((step - LEARNING_STARTS) / decay_steps, 1.0)
    return 1.0 - (1.0 - epsilon_min) * progress


def parse_positions(value: str) -> list[float]:
    """Parse and validate a comma-separated string of target portfolio exposures."""
    try:
        return validate_positions(value.split(","))
    except ValueError as exc:
        raise ValueError("Invalid positions") from exc


def position_change_penalty(
    previous_action: int,
    action: int,
    coefficient: float,
    positions: Sequence[float] | None = None,
) -> float:
    """Compute linear L1 turnover shaping penalty ``c * |p_t - p_{t-1}|``."""
    active_positions = POSITIONS if positions is None else positions
    previous_position = active_positions[previous_action]
    current_position = active_positions[action]
    return coefficient * abs(current_position - previous_position)


def build_parser() -> argparse.ArgumentParser:
    """Construct the CLI argument parser with full parameter descriptions."""
    parser = argparse.ArgumentParser(description=__doc__)

    parser.add_argument(
        "--algorithm",
        choices=["dqn", "ddqn"],
        default="dqn",
        help="Q-learning variant: vanilla 'dqn' or Double DQN 'ddqn' (default: dqn).",
    )
    parser.add_argument(
        "--feature-set",
        choices=SUPPORTED_FEATURE_SETS,
        default="base",
        help=(
            "Observation feature set: 'base' (5 features), 'momentum' (8 features, "
            "V4 only), 'normalized', or one of the nine E12 feature sets "
            "(default: base)."
        ),
    )
    parser.add_argument(
        "--lr",
        type=float,
        default=CONFIG["lr"],
        help=f"Adam learning rate (default: {CONFIG['lr']}).",
    )
    parser.add_argument(
        "--gamma",
        type=float,
        default=CONFIG["gamma"],
        help=f"MDP discount factor in [0, 1] (default: {CONFIG['gamma']}).",
    )
    parser.add_argument(
        "--buffer-size",
        type=int,
        default=CONFIG["buffer_size"],
        help=(
            f"Replay buffer capacity in transitions (default: {CONFIG['buffer_size']})."
        ),
    )
    parser.add_argument(
        "--batch-size",
        type=int,
        default=CONFIG["batch_size"],
        help=f"Mini-batch size per optimizer update (default: {CONFIG['batch_size']}).",
    )
    parser.add_argument(
        "--target-update-freq",
        type=int,
        default=CONFIG["target_update_freq"],
        help=(
            "Hard target-network sync interval in optimizer updates "
            f"(default: {CONFIG['target_update_freq']})."
        ),
    )
    parser.add_argument(
        "--train-freq",
        type=int,
        default=TRAIN_FREQ,
        help=f"Environment steps between optimizer updates (default: {TRAIN_FREQ}).",
    )
    parser.add_argument(
        "--positions",
        help="Comma-separated target exposures (e.g., --positions=-1,0,1).",
    )
    parser.add_argument(
        "--hidden-size",
        type=int,
        default=CONFIG["hidden_size"],
        help=(
            f"Hidden layer width for the 2-layer MLP "
            f"(default: {CONFIG['hidden_size']})."
        ),
    )
    parser.add_argument(
        "--epsilon-decay-steps",
        type=int,
        default=EPSILON_DECAY_STEPS,
        help=(
            "Linear epsilon decay duration in steps after warmup "
            f"(default: {EPSILON_DECAY_STEPS})."
        ),
    )
    parser.add_argument(
        "--epsilon-min",
        type=float,
        default=EPSILON_MIN,
        help=f"Minimum exploration epsilon floor (default: {EPSILON_MIN}).",
    )
    parser.add_argument(
        "--turnover-penalty",
        type=float,
        default=0.0,
        help="L1 reward shaping penalty per unit exposure change (default: 0.0).",
    )
    parser.add_argument(
        "--window",
        choices=list(WINDOWS),
        default="V4",
        help="Expanding chronological validation window V1..V4 (default: V4).",
    )
    parser.add_argument(
        "--steps",
        type=int,
        default=80000,
        help="Total environment interaction budget (default: 80000).",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=42,
        help="Base RNG seed for Python, NumPy, PyTorch, and TradingEnv (default: 42).",
    )
    parser.add_argument(
        "--device",
        choices=["cpu", "cuda"],
        default="cpu",
        help="PyTorch compute device (default: cpu).",
    )
    parser.add_argument(
        "--run-id",
        required=True,
        help="Unique experiment run identifier under results/ and models/.",
    )
    parser.add_argument(
        "--replay",
        choices=["uniform", "per"],
        default="uniform",
        help="Experience replay sampler: 'uniform' or 'per' (default: uniform).",
    )
    parser.add_argument(
        "--per-alpha",
        type=float,
        default=0.6,
        help="PER prioritization exponent alpha in [0, 1] (default: 0.6).",
    )
    parser.add_argument(
        "--per-beta-start",
        type=float,
        default=0.4,
        help="Initial PER importance-sampling exponent beta (default: 0.4).",
    )

    # Opt-in V2 stabilization, MDP alignment, PER fix, and output flags.
    parser.add_argument(
        "--bootstrap-on-truncation",
        action="store_true",
        help=(
            "Store float(terminated) instead of float(terminated or truncated) in "
            "replay so finite window truncation still bootstraps Q(s', a')."
        ),
    )
    parser.add_argument(
        "--loss",
        choices=["mse", "huber"],
        default="mse",
        help="TD loss function: 'mse' (historical) or 'huber' (default: mse).",
    )
    parser.add_argument(
        "--huber-delta",
        type=float,
        default=1.0,
        help="Delta threshold for Huber loss (default: 1.0).",
    )
    parser.add_argument(
        "--grad-clip",
        type=float,
        default=None,
        help="Optional global L2 gradient-norm clip threshold (default: disabled).",
    )
    parser.add_argument(
        "--layer-norm",
        action="store_true",
        help="Insert LayerNorm before each ReLU activation in QNetwork.",
    )
    parser.add_argument(
        "--initial-position",
        choices=["0", "random"],
        default="0",
        help="Episode starting position: '0' (cash) or 'random' (default: 0).",
    )
    parser.add_argument(
        "--reward-mode",
        choices=["raw", "risk_adjusted"],
        default="raw",
        help="Hourly environment reward mode: 'raw' or 'risk_adjusted' (default: raw).",
    )
    parser.add_argument(
        "--reward-scale",
        type=float,
        default=1.0,
        help="Positive multiplicative factor applied to hourly rewards (default: 1.0).",
    )
    parser.add_argument(
        "--ruin-penalty",
        type=float,
        default=0.0,
        help="Explicit non-negative penalty subtracted on liquidation (default: 0.0).",
    )
    parser.add_argument(
        "--normalize-obs",
        action="store_true",
        help="Standardize observations with a train-only CausalObservationNormalizer.",
    )
    parser.add_argument(
        "--per-epsilon",
        type=float,
        default=1e-6,
        help="Positive priority floor epsilon for PER (default: 1e-6).",
    )
    parser.add_argument(
        "--per-stratified",
        action="store_true",
        help="Enable Schaul et al. (2015) stratified segment sampling in PER.",
    )
    parser.add_argument(
        "--per-is-norm",
        choices=["global", "batch"],
        default="global",
        help="PER IS normalization: 'global' (E8) or 'batch' (V2) (default: global).",
    )
    parser.add_argument(
        "--per-dynamic-max-priority",
        action="store_true",
        help="Track active leaf max priority in PER instead of sticky >= 1.0.",
    )
    parser.add_argument(
        "--eval-freq",
        type=int,
        default=0,
        help=(
            "Evaluate greedy validation every N steps and save best_dqn.pt "
            "(0 disables periodic checkpoints, default: 0)."
        ),
    )
    parser.add_argument(
        "--deterministic-cuda",
        action="store_true",
        help="Enable PyTorch deterministic cuDNN/algorithm flags for CUDA runs.",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=None,
        help="Optional custom directory for config, CSVs, and model weights.",
    )
    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Allow replacing an existing run directory (blocked for frozen 'final').",
    )

    return parser


def _validate_core_args(
    args: argparse.Namespace,
    custom_positions: bool,
    *,
    final_training: bool,
) -> None:
    """Validate historical E1-E11 protocol rules and final-training protections."""
    if final_training and custom_positions:
        raise ValueError("Final training requires historical positions")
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


def _validate_scalar_bounds(args: argparse.Namespace) -> None:
    """Validate positive/bounded scalar training and V2 numeric parameters."""
    checks: tuple[tuple[bool, str], ...] = (
        (
            bool(np.isfinite(args.turnover_penalty)) and args.turnover_penalty >= 0,
            "Invalid turnover penalty",
        ),
        (args.epsilon_decay_steps > 0, "Invalid epsilon decay steps"),
        (
            bool(np.isfinite(args.epsilon_min)) and 0 <= args.epsilon_min <= 1,
            "Invalid minimum epsilon",
        ),
        (bool(np.isfinite(args.lr)) and args.lr > 0, "Invalid learning rate"),
        (args.hidden_size > 0, "Invalid hidden size"),
        (
            bool(np.isfinite(args.huber_delta)) and args.huber_delta > 0,
            "Invalid Huber delta",
        ),
        (
            args.grad_clip is None
            or (bool(np.isfinite(args.grad_clip)) and args.grad_clip > 0),
            "Invalid gradient clip threshold",
        ),
        (
            bool(np.isfinite(args.reward_scale)) and args.reward_scale > 0,
            "Invalid reward scale",
        ),
        (
            bool(np.isfinite(args.ruin_penalty)) and args.ruin_penalty >= 0,
            "Invalid ruin penalty",
        ),
        (
            bool(np.isfinite(args.per_epsilon)) and args.per_epsilon > 0,
            "Invalid PER epsilon",
        ),
        (args.eval_freq >= 0, "Invalid evaluation frequency"),
    )
    for valid, message in checks:
        if not valid:
            raise ValueError(message)


def _validate_hyperparameters(
    args: argparse.Namespace,
    *,
    final_training: bool,
) -> int:
    """Validate replay/update hyperparameters and return planned optimizer updates."""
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

    updates_budget = planned_updates(args.steps, args.train_freq, args.batch_size)
    if updates_budget < 1:
        raise ValueError("Training budget permits no optimizer updates")
    if args.steps <= LEARNING_STARTS:
        raise ValueError("Training budget is too small")
    if args.device == "cuda" and not torch.cuda.is_available():
        raise RuntimeError("CUDA unavailable")
    return updates_budget


def _non_default(pairs: Sequence[tuple[str, Any, Any]]) -> dict[str, Any]:
    """Return ``{key: value}`` entries where ``value != default``."""
    return {key: value for key, value, default in pairs if value != default}


def _collect_v2_overrides(
    args: argparse.Namespace,
    *,
    final_training: bool,
) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any]]:
    """Collect opt-in V2 env, agent, and config overrides and guard final training."""
    env_options = _non_default(
        [
            ("initial_position", args.initial_position, "0"),
            ("reward_mode", args.reward_mode, "raw"),
            ("reward_scale", args.reward_scale, 1.0),
            ("ruin_penalty", args.ruin_penalty, 0.0),
            ("normalize_obs", args.normalize_obs, False),
        ]
    )
    agent_v2_kwargs = _non_default(
        [
            ("loss_type", args.loss, "mse"),
            ("huber_delta", args.huber_delta, 1.0),
            ("grad_clip", args.grad_clip, None),
            ("use_layer_norm", args.layer_norm, False),
        ]
    )
    v2_config = {
        **env_options,
        **_non_default(
            [
                ("bootstrap_on_truncation", args.bootstrap_on_truncation, False),
                ("loss", args.loss, "mse"),
                ("huber_delta", args.huber_delta, 1.0),
                ("grad_clip", args.grad_clip, None),
                ("layer_norm", args.layer_norm, False),
                ("eval_freq", args.eval_freq, 0),
                ("deterministic_cuda", args.deterministic_cuda, False),
            ]
        ),
    }
    per_v2 = _non_default(
        [
            ("per_epsilon", args.per_epsilon, 1e-6),
            ("per_stratified", args.per_stratified, False),
            ("per_is_norm", args.per_is_norm, "global"),
            ("per_dynamic_max_priority", args.per_dynamic_max_priority, False),
        ]
    )

    if final_training and (v2_config or per_v2):
        raise ValueError("Final training requires historical V2 defaults")
    if (
        final_training
        and args.overwrite
        and args.output_dir is None
        and args.run_id == "final"
    ):
        raise ValueError("Refusing to overwrite frozen final run directory")

    return env_options, agent_v2_kwargs, v2_config


def validate_args(args: argparse.Namespace, *, final_training: bool) -> _RunPlan:
    """Validate all CLI arguments and assemble an immutable run plan."""
    positions = (
        POSITIONS.copy() if args.positions is None else parse_positions(args.positions)
    )
    custom_positions = positions != POSITIONS
    position_options = {"positions": positions} if custom_positions else {}

    _validate_core_args(args, custom_positions, final_training=final_training)
    _validate_scalar_bounds(args)
    updates_budget = _validate_hyperparameters(args, final_training=final_training)
    env_options, agent_v2_kwargs, v2_config = _collect_v2_overrides(
        args, final_training=final_training
    )

    agent_config = {
        **CONFIG,
        "lr": args.lr,
        "gamma": args.gamma,
        "hidden_size": args.hidden_size,
        "buffer_size": args.buffer_size,
        "batch_size": args.batch_size,
        "target_update_freq": args.target_update_freq,
    }

    per_config: dict[str, Any] = {}
    if args.replay == "per":
        per_config = {
            "per_alpha": args.per_alpha,
            "per_beta_start": args.per_beta_start,
            "per_beta_end": 1.0,
            "per_updates": updates_budget,
            **_non_default(
                [
                    ("per_epsilon", args.per_epsilon, 1e-6),
                    ("per_stratified", args.per_stratified, False),
                    ("per_is_norm", args.per_is_norm, "global"),
                    ("per_dynamic_max_priority", args.per_dynamic_max_priority, False),
                ]
            ),
        }

    return _RunPlan(
        positions=positions,
        custom_positions=custom_positions,
        position_options=position_options,
        env_options=env_options,
        updates_budget=updates_budget,
        agent_config=agent_config,
        agent_v2_kwargs=agent_v2_kwargs,
        per_config=per_config,
        v2_config_overrides=v2_config,
    )


def build_config(
    args: argparse.Namespace,
    plan: _RunPlan,
    *,
    final_training: bool,
) -> dict[str, Any]:
    """Build the run configuration dict preserving exact historical E1-E11 keys."""
    split_meta = (
        {
            "training_mode": "final",
            "train_start": TRAIN_START,
            "train_end_exclusive": FINAL_TRAIN_END_EXCLUSIVE,
            "train_observations": FINAL_TRAIN_OBSERVATIONS,
        }
        if final_training
        else {
            "window": args.window,
            **window_dates(args.window),
        }
    )

    config: dict[str, Any] = {
        **plan.agent_config,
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
        **split_meta,
    }

    if plan.custom_positions:
        config["positions"] = plan.positions
    if args.replay == "per":
        config.update({"replay": "per", **plan.per_config})
    if plan.v2_config_overrides:
        config.update(plan.v2_config_overrides)

    return config


def _seed_everything(seed: int, device: str, *, deterministic_cuda: bool) -> None:
    """Seed Python, NumPy, and PyTorch RNGs deterministically."""
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    if device == "cuda":
        torch.cuda.manual_seed_all(seed)
        if deterministic_cuda:
            torch.backends.cudnn.deterministic = True
            torch.backends.cudnn.benchmark = False
            torch.use_deterministic_algorithms(True, warn_only=True)
    torch.set_num_threads(1)


def _prepare_output_dirs(args: argparse.Namespace) -> tuple[Path, Path]:
    """Create result/model dirs, honoring ``--output-dir`` and ``--overwrite``."""
    if args.output_dir is not None:
        output = args.output_dir
        model_dir = args.output_dir
    else:
        output = ROOT / "results" / args.run_id
        model_dir = ROOT / "models" / args.run_id

    if not args.overwrite and (output.exists() or model_dir.exists()):
        raise FileExistsError("Run ID already exists")

    if args.overwrite:
        if output.exists():
            shutil.rmtree(output)
        if model_dir != output and model_dir.exists():
            shutil.rmtree(model_dir)

    output.mkdir(parents=True, exist_ok=True)
    model_dir.mkdir(parents=True, exist_ok=True)
    return output, model_dir


def _initial_action_from_info(info: dict[str, Any], positions: Sequence[float]) -> int:
    """Resolve the starting action index from ``env.reset()`` info."""
    pos = info.get("position", 0)
    if pos in positions:
        return list(positions).index(pos)
    return list(positions).index(0)


def _maybe_save_best_checkpoint(
    args: argparse.Namespace,
    agent: Any,
    plan: _RunPlan,
    *,
    step: int,
    best_return: float,
    model_dir: Path,
    output: Path,
    normalizer: Any,
) -> float:
    """Run periodic greedy validation and persist ``best_dqn.pt`` on improvement."""
    val_kwargs: dict[str, Any] = {**plan.position_options}
    if args.normalize_obs:
        val_kwargs["normalize_obs"] = True
        val_kwargs["normalizer"] = normalizer

    metrics = evaluate_validation(
        agent,
        seed=args.seed,
        feature_set=args.feature_set,
        window=args.window,
        **val_kwargs,
    )
    score = float(metrics.get("exact_portfolio_return", metrics["portfolio_return"]))
    if score > best_return:
        torch.save(agent.q_network.state_dict(), model_dir / "best_dqn.pt")
        sharpe = metrics.get("annualized_sharpe")
        safe_sharpe = (
            float(sharpe) if sharpe is not None and np.isfinite(sharpe) else None
        )
        write_json(
            output / "best_checkpoint.json",
            {
                "step": step,
                "updates": agent.updates,
                "exact_portfolio_return": score,
                "portfolio_return": metrics["portfolio_return"],
                "annualized_sharpe": safe_sharpe,
            },
        )
        return score
    return best_return


def train_loop(
    args: argparse.Namespace,
    env: Any,
    agent: Any,
    plan: _RunPlan,
    *,
    output: Path,
    model_dir: Path,
    final_training: bool,
    checkpoint_evaluator: Callable[..., float] | None = None,
) -> None:
    """Execute the fixed-budget interaction, replay, and periodic checkpoint loop."""
    evaluate_checkpoint = checkpoint_evaluator or _maybe_save_best_checkpoint
    history: list[dict[str, Any]] = []
    episode = 1
    episode_reward = 0.0
    episode_unshaped_reward = 0.0
    episode_penalty = 0.0
    episode_steps = 0
    episode_losses: list[float] = []
    best_val_return = float("-inf")
    normalizer = getattr(env.unwrapped, "observation_normalizer", None)

    state, info = env.reset(seed=args.seed)
    env.action_space.seed(args.seed)
    previous_action = _initial_action_from_info(info, plan.positions)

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
            positions=plan.positions,
        )
        shaped_reward = raw_reward - penalty
        if not np.isfinite(shaped_reward):
            raise RuntimeError("Non-finite shaped reward")

        previous_action = action
        episode_unshaped_reward += raw_reward
        episode_penalty += penalty

        episode_done = terminated or truncated
        # S1.4: only genuine terminal states (liquidation) zero bootstrap targets.
        buffer_done = (
            float(terminated) if args.bootstrap_on_truncation else float(episode_done)
        )
        agent.buffer.add(state, action, shaped_reward, next_state, buffer_done)

        if step >= LEARNING_STARTS and step % args.train_freq == 0:
            loss = agent.train_step()
            if loss is not None:
                episode_losses.append(loss)

        if (
            not final_training
            and args.eval_freq > 0
            and step >= LEARNING_STARTS
            and step % args.eval_freq == 0
        ):
            best_val_return = evaluate_checkpoint(
                args,
                agent,
                plan,
                step=step,
                best_return=best_val_return,
                model_dir=model_dir,
                output=output,
                normalizer=normalizer,
            )

        state = next_state
        episode_reward += shaped_reward
        episode_steps += 1

        if episode_done or step == args.steps:
            history.append(
                {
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
                    "completed": episode_done,
                    "terminated": terminated,
                    "truncated": truncated,
                }
            )
            pd.DataFrame(history).to_csv(output / "training.csv", index=False)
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
                episode_steps = 0
                episode_losses = []
                state, info = env.reset(seed=args.seed + episode - 1)
                previous_action = _initial_action_from_info(info, plan.positions)
        elif step % 1000 == 0:
            print(
                f"Step {step}/{args.steps} | "
                f"Epsilon {epsilon:.3f} | "
                f"Updates {agent.updates}",
                flush=True,
            )


def run_internal_validation(
    args: argparse.Namespace,
    agent: Any,
    plan: _RunPlan,
    *,
    output: Path,
    normalizer: Any,
) -> pd.DataFrame:
    """Evaluate the trained agent alongside static/random baselines on validation."""
    agents: dict[str, Any] = {
        ("DDQN" if args.algorithm == "ddqn" else "DQN"): agent,
        "Random": RandomAgent(n_actions=len(plan.positions), seed=args.seed),
        "BuyAndHold": BuyAndHoldAgent(),
        "Cash": CashAgent(),
        "Short": ShortAgent(),
    }

    comparisons: list[dict[str, Any]] = []
    print("===== INTERNAL VALIDATION =====", flush=True)

    for name, policy in agents.items():
        # Static benchmarks use the historical environment for comparability.
        matched = name in {"DQN", "DDQN", "Random"}
        options: dict[str, Any] = dict(plan.position_options) if matched else {}
        if matched and args.normalize_obs:
            options["normalize_obs"] = True
            options["normalizer"] = normalizer

        result = evaluate_validation(
            policy,
            seed=args.seed,
            feature_set=args.feature_set,
            window=args.window,
            **options,
        )
        row: dict[str, Any] = {"agent": name, "seed": args.seed, **result}
        if plan.custom_positions:
            row["action_positions"] = json.dumps(
                plan.positions if matched else POSITIONS
            )
            row["action_scope"] = "matched" if matched else "historical"
        comparisons.append(row)

    results = pd.DataFrame(comparisons)
    results.to_csv(output / "validation.csv", index=False)
    return results


def main(argv: Sequence[str] | None = None, *, final_training: bool = False) -> None:
    """Parse CLI arguments, train the configured RL agent, and run validation."""
    if not logging.getLogger().handlers:
        logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")

    args = build_parser().parse_args(argv)
    plan = validate_args(args, final_training=final_training)

    _seed_everything(
        args.seed,
        args.device,
        deterministic_cuda=args.deterministic_cuda,
    )
    output, model_dir = _prepare_output_dirs(args)

    config = build_config(args, plan, final_training=final_training)
    write_json(output / "config.json", config)

    if final_training:
        env = make_final_train_env()
    else:
        env = make_env(
            "train",
            feature_set=args.feature_set,
            window=args.window,
            **plan.position_options,
            **plan.env_options,
        )

    agent_class: type[DQNAgent] = (
        DoubleDQNAgent if args.algorithm == "ddqn" else DQNAgent
    )
    if args.replay == "per":
        agent_class = PrioritizedDoubleDQNAgent

    agent = agent_class(
        state_size=env.observation_space.shape[0],
        n_actions=env.action_space.n,
        seed=args.seed,
        device=args.device,
        **plan.agent_config,
        **plan.agent_v2_kwargs,
        **plan.per_config,
    )

    normalizer = getattr(env.unwrapped, "observation_normalizer", None)
    start = time.perf_counter()

    print(f"===== {args.algorithm.upper()} TRAINING =====", flush=True)
    print("Run:", args.run_id, flush=True)
    print("Device:", args.device, flush=True)
    print("Seed:", args.seed, flush=True)
    print("Budget:", args.steps, flush=True)

    try:
        train_loop(
            args,
            env,
            agent,
            plan,
            output=output,
            model_dir=model_dir,
            final_training=final_training,
        )
    finally:
        env.close()

    if agent.updates != plan.updates_budget:
        raise RuntimeError(
            f"Unexpected optimizer updates: {agent.updates} != {plan.updates_budget}"
        )

    elapsed = time.perf_counter() - start
    torch.save(agent.q_network.state_dict(), model_dir / "dqn.pt")
    if normalizer is not None:
        write_json(output / "observation_normalizer.json", normalizer.to_dict())

    if final_training:
        print("Training seconds:", round(elapsed, 2))
        print("Optimizer updates:", agent.updates)
        print("Model:", model_dir / "dqn.pt")
        print("FINAL TRAINING OK")
        return

    results = run_internal_validation(
        args,
        agent,
        plan,
        output=output,
        normalizer=normalizer,
    )
    print(results.to_string(index=False))
    print("Training seconds:", round(elapsed, 2))
    print("Optimizer updates:", agent.updates)
    print("TRAINING AND VALIDATION OK")


if __name__ == "__main__":
    main()

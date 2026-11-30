"""Evaluate the frozen final DDQN (or an explicit checkpoint) with the course evaluator.

Preserves frozen-artifact SHA-256 and config verification by default while
supporting ``--model-path``, ``--output-dir``, and ``--overwrite`` for isolated
local evaluations without modifying frozen ``eval/evaluation_results.csv``.
"""

from __future__ import annotations

import argparse
import logging
import os
import random
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import gymnasium as gym
import numpy as np
import pandas as pd
import torch

from src.agents.dqn import DoubleDQNAgent
from src.rl_trading.config import (
    BORROW_INTEREST_RATE,
    EVAL,
    EVAL_END_EXCLUSIVE,
    EVAL_OBSERVATIONS,
    EVAL_START,
    FINAL_CONFIG,
    FINAL_MODEL_SHA256,
    POSITIONS,
    RESULTS,
    TRADING_FEES,
    WINDOWS,
)
from src.rl_trading.config import ROOT as ROOT
from src.rl_trading.io import read_json, sha256_file
from src.teacher_evaluator import evaluate_agent
from src.trading_env import (
    DATA,
    load_window_data,
    prepare_env_data,
)

LOGGER = logging.getLogger(__name__)
FINAL: Path = RESULTS / "final"
MODEL_HASH: str = FINAL_MODEL_SHA256

EVALUATION_SEED: int = 42
NUM_EPISODES: int = 10
EXPECTED_FINAL_PARAMS: int = 18181

CSV_COLUMNS: list[str] = [
    "episode",
    "portfolio_return",
    "market_return",
    "excess_return",
    "steps",
    "total_reward",
]


def load_final_agent(
    *,
    model_path: Path | None = None,
    config_path: Path | None = None,
    expected_hash: str | None = None,
) -> DoubleDQNAgent:
    """Load and verify the frozen final DDQN agent (or an explicit checkpoint).

    When ``model_path`` is ``None``, verifies ``results/final/config.json``
    against :data:`FINAL_CONFIG` and checks ``results/final/dqn.pt`` against
    :data:`MODEL_HASH`.

    Args:
        model_path: Optional alternative ``.pt`` checkpoint path.
        config_path: Optional ``config.json`` path (defaults to ``FINAL/config.json``).
        expected_hash: Optional SHA-256 hex digest to verify when ``model_path``
            is custom (always defaults to :data:`MODEL_HASH` for the frozen model).

    Returns:
        Eval-mode, gradient-frozen :class:`DoubleDQNAgent`.
    """
    cfg_file = FINAL / "config.json" if config_path is None else config_path
    config = read_json(cfg_file)

    is_frozen_default = model_path is None and config_path is None
    if is_frozen_default and config != FINAL_CONFIG:
        raise ValueError("Unexpected final configuration")

    model_file = FINAL / "dqn.pt" if model_path is None else model_path
    hash_to_check = MODEL_HASH if is_frozen_default else expected_hash
    if hash_to_check is not None:
        actual_hash = sha256_file(model_file)
        if actual_hash != hash_to_check:
            raise ValueError("Final model hash mismatch")

    weights = torch.load(model_file, map_location="cpu", weights_only=True)
    if (
        is_frozen_default
        and sum(p.numel() for p in weights.values()) != EXPECTED_FINAL_PARAMS
    ):
        raise ValueError("Unexpected parameter count")
    if not all(torch.isfinite(p).all() for p in weights.values()):
        raise ValueError("Non-finite model weights")

    positions = config.get("positions", POSITIONS)
    use_layer_norm = bool(config.get("layer_norm", False))
    first_weight = next(iter(weights.values()))
    state_size = int(first_weight.shape[1])

    agent = DoubleDQNAgent(
        state_size=state_size,
        n_actions=len(positions),
        hidden_size=config["hidden_size"],
        lr=config["lr"],
        gamma=config["gamma"],
        batch_size=config["batch_size"],
        buffer_size=config["buffer_size"],
        target_update_freq=config["target_update_freq"],
        seed=config["seed"],
        device="cpu",
        use_layer_norm=use_layer_norm,
    )
    agent.q_network.load_state_dict(weights, strict=True)
    agent.q_network.eval()
    agent.q_network.requires_grad_(False)
    return agent


def load_evaluation_data(official: bool = False) -> pd.DataFrame:
    """Load the validated 744-hour official evaluation or V4 smoke dataset."""
    if official:
        frame = pd.read_pickle(DATA / "evaluation.pkl")
        start = EVAL_START
        end = EVAL_END_EXCLUSIVE
    else:
        frame = load_window_data("validation", window="V4")
        v4 = WINDOWS["V4"]
        start = v4.validation_start
        end = v4.validation_end_exclusive

    expected = pd.date_range(start, end, freq="h", tz="UTC", inclusive="left")
    if not frame.index.equals(expected):
        raise ValueError("Invalid evaluation chronology")
    if len(frame) != EVAL_OBSERVATIONS:
        raise ValueError("Invalid evaluation size")
    return frame


def make_evaluation_env(frame: pd.DataFrame) -> gym.Env:
    """Build the official 5-action ``TradingEnv`` with ``initial_position='random'``."""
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


def check_results(results: pd.DataFrame, num_episodes: int) -> None:
    """Validate schema, finiteness, step bounds, and excess-return identity."""
    if list(results.columns) != CSV_COLUMNS:
        raise ValueError("Invalid CSV format")
    if len(results) != num_episodes:
        raise ValueError("Invalid episode count")

    np.testing.assert_array_equal(results["episode"], np.arange(1, num_episodes + 1))

    if not np.isfinite(results.to_numpy(dtype=float)).all():
        raise ValueError("Non-finite evaluation results")
    if not results["steps"].between(1, EVAL_OBSERVATIONS - 1).all():
        raise ValueError("Invalid episode length")

    np.testing.assert_allclose(
        results["excess_return"],
        results["portfolio_return"] - results["market_return"],
        atol=1e-12,
    )


def _resolve_output_path(
    *,
    official: bool,
    output_dir: Path | None,
    overwrite: bool,
) -> Path:
    """Resolve destination CSV path while protecting frozen official results."""
    filename = "evaluation_results.csv" if official else "evaluation_smoke.csv"
    if output_dir is None:
        if official and overwrite:
            raise ValueError(
                "Refusing to overwrite frozen eval/evaluation_results.csv; "
                "specify --output-dir instead."
            )
        folder = EVAL if official else FINAL
    else:
        folder = output_dir

    folder.mkdir(parents=True, exist_ok=True)
    output = folder / filename
    if output.exists() and not overwrite:
        raise FileExistsError(output)
    return output


def run_evaluation(
    official: bool = False,
    *,
    model_path: Path | None = None,
    output_dir: Path | None = None,
    overwrite: bool = False,
) -> pd.DataFrame:
    """Execute the 10-episode teacher evaluator and write verified CSV outputs."""
    torch.set_num_threads(1)

    agent = load_final_agent(model_path=model_path)
    frame = load_evaluation_data(official=official)

    # gym-trading-env 0.3.5 calls global np.random.choice(self.positions) inside
    # TradingEnv.reset() when initial_position="random", so legacy NumPy seeding
    # is mandatory alongside env.unwrapped.np_random for bit-exact reproducibility.
    random.seed(EVALUATION_SEED)
    np.random.seed(EVALUATION_SEED)
    torch.manual_seed(EVALUATION_SEED)

    output = _resolve_output_path(
        official=official,
        output_dir=output_dir,
        overwrite=overwrite,
    )
    temporary = output.with_suffix(".tmp.csv")
    if temporary.exists() and not overwrite:
        raise FileExistsError(temporary)

    env = make_evaluation_env(frame)
    env.unwrapped.np_random = np.random.default_rng(EVALUATION_SEED)
    env.action_space.seed(EVALUATION_SEED)

    before = {key: value.clone() for key, value in agent.q_network.state_dict().items()}

    try:
        # The course evaluator invokes env.get_metrics() directly on the unwrapped env.
        results = evaluate_agent(
            agent,
            env.unwrapped,
            num_episodes=NUM_EPISODES,
            max_steps=None,
            render=False,
            csv_path=temporary,
        )
        check_results(results, NUM_EPISODES)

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
        os.replace(temporary, output)
    except BaseException:
        temporary.unlink(missing_ok=True)
        raise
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


def build_parser() -> argparse.ArgumentParser:
    """Build the CLI parser for frozen or custom final evaluation."""
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument(
        "--smoke",
        action="store_true",
        help="Run a 10-episode verification on internal V4 validation data.",
    )
    group.add_argument(
        "--official",
        action="store_true",
        help="Run the 10-episode evaluation on the official BTC/USDT evaluation split.",
    )
    parser.add_argument(
        "--model-path",
        type=Path,
        default=None,
        help=(
            "Optional custom PyTorch .pt checkpoint path (defaults to the frozen "
            "verified checkpoint at results/final/dqn.pt)."
        ),
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=None,
        help="Optional directory for saving the evaluation CSV safely outside eval/.",
    )
    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Allow replacing an existing CSV inside --output-dir or smoke output.",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> Any:
    """Parse CLI arguments and run teacher evaluation."""
    if not logging.getLogger().handlers:
        logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")

    args = build_parser().parse_args(argv)
    return run_evaluation(
        official=args.official,
        model_path=args.model_path,
        output_dir=args.output_dir,
        overwrite=args.overwrite,
    )


if __name__ == "__main__":
    main()

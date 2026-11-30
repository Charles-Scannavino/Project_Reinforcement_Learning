"""Greedy internal validation evaluator with exact return and financial risk metrics."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

import numpy as np

from src.rl_trading.preprocessing import CausalObservationNormalizer
from src.rl_trading.stats import (
    annualized_sharpe,
    annualized_sortino,
    calmar_ratio,
    max_drawdown,
)
from src.trading_env import make_env, validate_positions


def _set_eval_mode(agent: Any) -> tuple[Any | None, bool]:
    """Switch an agent's PyTorch ``q_network`` to eval mode and remember prior state."""
    network = getattr(agent, "q_network", None)
    if network is None or not hasattr(network, "eval"):
        return None, False
    was_training = bool(getattr(network, "training", False))
    network.eval()
    return network, was_training


def _summarize_validation_curve(
    valuations: list[float],
    *,
    terminated: bool,
) -> dict[str, float]:
    """Compute exact return and annualized risk ratios from an equity trajectory."""
    curve = np.asarray(valuations, dtype=np.float64)
    exact_portfolio_return = float(curve[-1] / curve[0] - 1.0)
    if not terminated and len(curve) >= 3 and bool((curve > 0.0).all()):
        hourly_returns = np.diff(curve) / curve[:-1]
        return {
            "exact_portfolio_return": exact_portfolio_return,
            "annualized_sharpe": annualized_sharpe(hourly_returns),
            "annualized_sortino": annualized_sortino(hourly_returns),
            "max_drawdown": max_drawdown(curve),
            "calmar_ratio": calmar_ratio(curve),
        }
    return {
        "exact_portfolio_return": exact_portfolio_return,
        "annualized_sharpe": float("nan"),
        "annualized_sortino": float("nan"),
        "max_drawdown": 1.0 if terminated else float("nan"),
        "calmar_ratio": float("nan"),
    }


def _build_env_options(
    active_positions: list[float],
    *,
    positions: Sequence[float] | None,
    normalize_obs: bool,
    normalizer: CausalObservationNormalizer | None,
    initial_position: float | str,
) -> dict[str, Any]:
    """Collect only non-default ``make_env`` keyword arguments."""
    options: dict[str, Any] = {}
    if positions is not None:
        options["positions"] = active_positions
    if normalize_obs:
        options["normalize_obs"] = True
        if normalizer is not None:
            options["normalizer"] = normalizer
    if initial_position != 0:
        options["initial_position"] = initial_position
    return options


def evaluate_validation(
    agent: Any,
    seed: int = 42,
    feature_set: str = "base",
    window: str = "V4",
    positions: Sequence[float] | None = None,
    *,
    normalize_obs: bool = False,
    normalizer: CausalObservationNormalizer | None = None,
    initial_position: float | str = 0,
) -> dict[str, Any]:
    """Run a single deterministic greedy rollout on an internal validation window.

    Preserves every historical output key (``portfolio_return``, ``market_return``,
    ``excess_return``, ``steps``, ``total_reward``, ``action_changes``,
    ``terminated``, ``truncated``, ``action_{i}_count``) and augments them with
    exact unrounded return, annualized Sharpe/Sortino, maximum drawdown, Calmar
    ratio, and notional turnover.

    Args:
        agent: Policy exposing ``choose_action_eval(state) -> int``.
        seed: Environment reset and action-space seed.
        feature_set: Feature set identifier (``"base"``, ``"momentum"``,
            ``"normalized"``).
        window: Expanding validation window in ``V1..V4``.
        positions: Optional custom target exposure levels.
        normalize_obs: Enable train-fitted observation standardization.
        normalizer: Optional pre-fitted :class:`CausalObservationNormalizer`.
        initial_position: Initial exposure (default ``0``).

    Returns:
        Dictionary of performance, behavioral, and risk-adjusted metrics.
    """
    active_positions = validate_positions(positions)
    options = _build_env_options(
        active_positions,
        positions=positions,
        normalize_obs=normalize_obs,
        normalizer=normalizer,
        initial_position=initial_position,
    )
    env = make_env(
        "validation",
        feature_set=feature_set,
        window=window,
        **options,
    )

    return evaluate_env(agent, env, seed=seed, active_positions=active_positions)


def evaluate_env(
    agent: Any,
    env: Any,
    *,
    seed: int,
    active_positions: list[float],
) -> dict[str, Any]:
    """Evaluate a caller-provided environment using the historical rollout."""
    network, was_training = _set_eval_mode(agent)
    reset_fn = getattr(agent, "reset", None)
    if callable(reset_fn):
        reset_fn()

    try:
        state, info = env.reset(seed=seed)
        env.action_space.seed(seed)

        terminated = False
        truncated = False
        total_reward = 0.0
        steps = 0

        counts = np.zeros(env.action_space.n, dtype=int)
        init_pos = float(info.get("position", 0.0))
        previous_action = (
            active_positions.index(init_pos)
            if init_pos in active_positions
            else active_positions.index(0)
        )
        prev_real_pos = float(info.get("real_position", init_pos))
        changes = 0
        notional_turnover = 0.0

        valuations: list[float] = [float(info.get("portfolio_valuation", 1000.0))]

        while not (terminated or truncated):
            action = agent.choose_action_eval(state)

            if not env.action_space.contains(action):
                raise ValueError(f"Invalid action: {action}")

            counts[action] += 1
            if action != previous_action:
                changes += 1
                notional_turnover += abs(active_positions[action] - prev_real_pos)
            previous_action = action

            state, reward, terminated, truncated, step_info = env.step(action)

            if not np.isfinite(reward):
                raise RuntimeError("Non-finite validation reward")

            total_reward += float(reward)
            steps += 1
            prev_real_pos = float(
                step_info.get("real_position", active_positions[action])
            )
            val = float(step_info.get("portfolio_valuation", valuations[-1]))
            valuations.append(val)

        metrics = env.unwrapped.get_metrics()
        portfolio = float(metrics["Portfolio Return"].strip("%")) / 100.0
        market = float(metrics["Market Return"].strip("%")) / 100.0
        risk_summary = _summarize_validation_curve(valuations, terminated=terminated)

        result: dict[str, Any] = {
            "portfolio_return": portfolio,
            "exact_portfolio_return": risk_summary["exact_portfolio_return"],
            "market_return": market,
            "excess_return": portfolio - market,
            "steps": steps,
            "total_reward": float(total_reward),
            "action_changes": changes,
            "notional_turnover": float(notional_turnover),
            "annualized_sharpe": risk_summary["annualized_sharpe"],
            "annualized_sortino": risk_summary["annualized_sortino"],
            "max_drawdown": risk_summary["max_drawdown"],
            "calmar_ratio": risk_summary["calmar_ratio"],
            "terminated": terminated,
            "truncated": truncated,
        }

        for i, count in enumerate(counts):
            result[f"action_{i}_count"] = int(count)

        return result

    finally:
        if network is not None and was_training:
            network.train()
        env.close()

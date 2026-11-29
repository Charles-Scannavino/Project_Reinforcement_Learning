"""Evaluate agents on internal validation only."""

import numpy as np

from src.trading_env import make_env, validate_positions


def evaluate_validation(
    agent, seed=42, feature_set="base", window="V4", positions=None
):
    active_positions = validate_positions(positions)
    options = {} if positions is None else {"positions": active_positions}
    env = make_env(
        "validation",
        feature_set=feature_set,
        window=window,
        **options,
    )

    try:
        state, _ = env.reset(seed=seed)
        env.action_space.seed(seed)

        terminated = False
        truncated = False
        total_reward = 0.0
        steps = 0

        counts = np.zeros(env.action_space.n, dtype=int)
        previous_action = active_positions.index(0)
        changes = 0

        while not (terminated or truncated):
            action = agent.choose_action_eval(state)

            if not env.action_space.contains(action):
                raise ValueError(f"Invalid action: {action}")

            counts[action] += 1
            changes += int(action != previous_action)
            previous_action = action

            state, reward, terminated, truncated, _ = env.step(action)

            if not np.isfinite(reward):
                raise RuntimeError("Non-finite validation reward")

            total_reward += reward
            steps += 1

        metrics = env.unwrapped.get_metrics()

        portfolio = float(metrics["Portfolio Return"].strip("%")) / 100.0

        market = float(metrics["Market Return"].strip("%")) / 100.0

        result = {
            "portfolio_return": portfolio,
            "market_return": market,
            "excess_return": portfolio - market,
            "steps": steps,
            "total_reward": float(total_reward),
            "action_changes": changes,
            "terminated": terminated,
            "truncated": truncated,
        }

        for i, count in enumerate(counts):
            result[f"action_{i}_count"] = int(count)

        return result

    finally:
        env.close()

"""Post-test diagnostics of the frozen official DDQN model; never train or select.

Wraps the official evaluation environment in a transparent ``TraceEnv`` proxy
so the verbatim course ``evaluate_agent`` function runs unmodified while full
hourly trajectories, risk metrics, and action distributions are recorded.
"""

from __future__ import annotations

import argparse
import logging
import random
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import torch

from src.evaluate_final import (
    EVALUATION_SEED,
    FINAL,
    MODEL_HASH,
    NUM_EPISODES,
    ROOT,
    check_results,
    load_evaluation_data,
    load_final_agent,
    make_evaluation_env,
)
from src.rl_trading.experiments import (
    RESULTS,
    add_output_args,
    atomic_output_dir,
    check_output_target,
    require,
    require_allclose,
    require_frames_close,
    sha256_file,
)
from src.teacher_evaluator import evaluate_agent
from src.trading_env import POSITIONS

logger = logging.getLogger(__name__)

OFFICIAL: Path = ROOT / "eval" / "evaluation_results.csv"
EXPECTED_EPISODE_STEPS: int = 743
TEACHER_ROUNDING_TOL: float = 0.000050001
TRACE_NUMERIC_COLUMNS: list[str] = [
    "price",
    "portfolio_value",
    "target_position",
    "real_position",
    "reward",
]


def risk_metrics(values: Sequence[float] | np.ndarray | pd.Series) -> dict[str, float]:
    """Compute unannualized hourly risk metrics with zero risk-free rate.

    Uses hourly simple returns ``r_t = V_t / V_{t-1} - 1``, sample standard
    deviation (``ddof=1``) for volatility/Sharpe, and RMS negative returns for
    Sortino. Returns ``NaN`` for Sharpe or Sortino when the corresponding
    denominator is zero (e.g., constant 100% Cash portfolio).

    Args:
        values: One-dimensional sequence of at least three positive finite
            portfolio valuations.

    Returns:
        Dictionary with ``total_return``, ``max_drawdown``,
        ``hourly_volatility``, ``hourly_sharpe_rf0``, and ``hourly_sortino_rf0``.
    """
    arr = np.asarray(values, dtype=float)
    if (
        arr.ndim != 1
        or len(arr) < 3
        or not np.isfinite(arr).all()
        or bool((arr <= 0).any())
    ):
        raise ValueError("Expected at least three positive finite valuations")

    returns = arr[1:] / arr[:-1] - 1.0
    volatility = float(returns.std(ddof=1))
    downside = float(np.sqrt(np.mean(np.minimum(returns, 0.0) ** 2)))
    mean = float(returns.mean())
    return {
        "total_return": float(arr[-1] / arr[0] - 1.0),
        "max_drawdown": float(np.max(1.0 - arr / np.maximum.accumulate(arr))),
        "hourly_volatility": volatility,
        "hourly_sharpe_rf0": mean / volatility if volatility > 0 else np.nan,
        "hourly_sortino_rf0": mean / downside if downside > 0 else np.nan,
    }


class TraceEnv:
    """Transparent proxy recording reset and step info for ``evaluate_agent``."""

    def __init__(self, env: Any) -> None:
        self.env = env
        self.rows: list[dict[str, Any]] = []
        self.episode: int = 0
        self.step_number: int = 0

    def _record(
        self,
        info: Mapping[str, Any],
        action: int,
        reward: float,
        *,
        terminated: bool = False,
        truncated: bool = False,
    ) -> None:
        self.rows.append(
            {
                "episode": self.episode,
                "step": self.step_number,
                "date_utc": pd.to_datetime(info["date"], utc=True),
                "price": float(info["data_close"]),
                "portfolio_value": float(info["portfolio_valuation"]),
                "target_position": float(info["position"]),
                "real_position": float(info["real_position"]),
                "action": action,
                "reward": float(reward),
                "terminated": bool(terminated),
                "truncated": bool(truncated),
            }
        )

    def reset(self) -> tuple[Any, dict[str, Any]]:
        """Reset wrapped environment and log the initial state row (``action=-1``)."""
        obs, info = self.env.reset()
        self.episode += 1
        self.step_number = 0
        self._record(info, -1, 0.0)
        return obs, info

    def step(self, action: int) -> tuple[Any, float, bool, bool, dict[str, Any]]:
        """Forward ``step`` to wrapped environment and append the transition row."""
        obs, reward, terminated, truncated, info = self.env.step(action)
        self.step_number += 1
        self._record(
            info,
            int(action),
            float(reward),
            terminated=bool(terminated),
            truncated=bool(truncated),
        )
        return obs, reward, terminated, truncated, info

    def get_metrics(self) -> dict[str, str]:
        """Forward ``get_metrics`` to the wrapped environment."""
        return self.env.get_metrics()


def _validate_episode_trace(group: pd.DataFrame, expected_steps: int) -> pd.DataFrame:
    """Validate chronology, finiteness, actions, and termination of one episode."""
    ordered = group.sort_values("step")
    require(
        len(ordered) == expected_steps + 1
        and np.array_equal(ordered["step"], np.arange(expected_steps + 1)),
        "Invalid trace length or step sequence",
    )
    require(
        bool((ordered["date_utc"].diff().iloc[1:] == pd.Timedelta(hours=1)).all()),
        "Non-hourly trace",
    )
    require(
        bool(np.isfinite(ordered[TRACE_NUMERIC_COLUMNS].to_numpy()).all()),
        "Non-finite trace",
    )
    require(int(ordered.iloc[0]["action"]) == -1, "Missing reset row")
    require(
        bool(ordered.iloc[-1]["truncated"]) and not bool(ordered["terminated"].any()),
        "Unexpected episode ending",
    )
    require(not bool(ordered.iloc[:-1]["truncated"].any()), "Early truncation")

    selected = ordered.iloc[1:]
    require(
        bool(selected["action"].isin(range(len(POSITIONS))).all()),
        "Invalid action",
    )
    require_allclose(
        selected["target_position"],
        [POSITIONS[int(a)] for a in selected["action"]],
        atol=1e-12,
        rtol=1e-9,
        message="Target position does not match selected action",
    )
    return ordered


def summarize_trace(
    trace: pd.DataFrame,
    evaluation: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Validate recorded trajectories and compute risk, action, and behavior tables.

    Args:
        trace: Step-level trace DataFrame built from ``TraceEnv.rows``.
        evaluation: Episode summary DataFrame produced by ``evaluate_agent``.

    Returns:
        Tuple ``(risk_metrics_df, action_distribution_df, behavior_summary_df)``.
    """
    risks: list[dict[str, Any]] = []
    actions: list[dict[str, Any]] = []
    summaries: list[dict[str, Any]] = []

    for ep, group in trace.groupby("episode", sort=True):
        result = evaluation.loc[evaluation["episode"] == ep].iloc[0]
        n_steps = int(result["steps"])
        ordered = _validate_episode_trace(group, n_steps)
        selected = ordered.iloc[1:]

        for name, col, expected_ret in (
            ("DDQN", "portfolio_value", float(result["portfolio_return"])),
            ("Market", "price", float(result["market_return"])),
        ):
            metrics = risk_metrics(ordered[col])
            # Teacher evaluator reports percentages rounded to 2 decimal places.
            require(
                abs(metrics["total_return"] - expected_ret) <= TEACHER_ROUNDING_TOL,
                "Trace and teacher return disagree",
            )
            risks.append({"episode": ep, "series": name, **metrics})

        require_allclose(
            float(selected["reward"].sum()),
            float(result["total_reward"]),
            atol=1e-8,
            rtol=1e-7,
            message="Trace reward sum disagrees with teacher total_reward",
        )

        delta = ordered["target_position"].diff().iloc[1:].abs()
        summaries.append(
            {
                "episode": ep,
                "steps": n_steps,
                "initial_position": ordered.iloc[0]["target_position"],
                "mean_target_position": float(selected["target_position"].mean()),
                "mean_real_position_at_hour_start": float(
                    ordered.iloc[:-1]["real_position"].mean()
                ),
                "mean_absolute_real_position_at_hour_start": float(
                    ordered.iloc[:-1]["real_position"].abs().mean()
                ),
                "position_changes": int((delta > 0).sum()),
                "sum_absolute_target_position_changes": float(delta.sum()),
            }
        )
        for action_idx, position in enumerate(POSITIONS):
            count = int((selected["action"] == action_idx).sum())
            actions.append(
                {
                    "episode": ep,
                    "action": action_idx,
                    "position": position,
                    "count": count,
                    "fraction": count / n_steps,
                }
            )

    return pd.DataFrame(risks), pd.DataFrame(actions), pd.DataFrame(summaries)


def main(argv: Sequence[str] | None = None) -> Path:
    """Replay the frozen official DDQN model and publish diagnostic CSV tables."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--period",
        required=True,
        choices=["V4", "official"],
        help="Evaluation period to diagnose (V4 smoke or frozen official test).",
    )
    add_output_args(parser)
    args = parser.parse_args(argv)

    official = args.period == "official"
    dest_dir = args.output_dir or (RESULTS / "analysis" / args.period)
    check_output_target(dest_dir, overwrite=args.overwrite)

    source = OFFICIAL if official else FINAL / "evaluation_smoke.csv"
    source_bytes = source.read_bytes()
    expected = pd.read_csv(source)
    check_results(expected, NUM_EPISODES)
    require(
        bool((expected["steps"] == EXPECTED_EPISODE_STEPS).all()),
        "Expected complete historical episodes",
    )

    torch.set_num_threads(1)
    agent = load_final_agent()
    frame = load_evaluation_data(official=official)
    random.seed(EVALUATION_SEED)
    np.random.seed(EVALUATION_SEED)
    torch.manual_seed(EVALUATION_SEED)

    env = make_evaluation_env(frame)
    env.unwrapped.np_random = np.random.default_rng(EVALUATION_SEED)
    env.action_space.seed(EVALUATION_SEED)
    before = {k: v.clone() for k, v in agent.q_network.state_dict().items()}
    proxy = TraceEnv(env.unwrapped)

    try:
        with atomic_output_dir(dest_dir, overwrite=args.overwrite) as staging:
            reproduced = evaluate_agent(
                agent,
                proxy,
                num_episodes=NUM_EPISODES,
                max_steps=None,
                render=False,
                csv_path=staging / "reproduced_evaluation.csv",
            )
            check_results(reproduced, NUM_EPISODES)
            require_frames_close(
                expected,
                reproduced,
                atol=1e-12,
                rtol=1e-9,
                context="Reproduced evaluation vs published CSV",
            )
            trace = pd.DataFrame(proxy.rows)
            risks, actions, behavior = summarize_trace(trace, reproduced)
            trace.to_csv(staging / "portfolio_history.csv", index=False)
            risks.to_csv(staging / "risk_metrics.csv", index=False)
            actions.to_csv(staging / "action_distribution.csv", index=False)
            behavior.to_csv(staging / "behavior_summary.csv", index=False)

            require(
                all(
                    torch.equal(v, agent.q_network.state_dict()[k])
                    for k, v in before.items()
                ),
                "Model weights mutated during evaluation",
                exc_type=RuntimeError,
            )
            require(
                source.read_bytes() == source_bytes,
                "Original evaluation CSV changed",
                exc_type=RuntimeError,
            )
            require(
                sha256_file(FINAL / "dqn.pt") == MODEL_HASH,
                "Official model hash changed",
                exc_type=RuntimeError,
            )
    finally:
        env.close()

    logger.info("Frozen-model diagnostics written to %s", dest_dir)
    print(risks.to_string(index=False))
    print(behavior.to_string(index=False))
    print("FROZEN MODEL DIAGNOSTICS OK:", dest_dir)
    return dest_dir


if __name__ == "__main__":
    main()

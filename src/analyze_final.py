"""Post-test diagnostics of the frozen official model; never train or select."""

import argparse
import hashlib
import random
import tempfile
from pathlib import Path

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
from src.teacher_evaluator import evaluate_agent
from src.trading_env import POSITIONS

OFFICIAL = ROOT / "eval" / "evaluation_results.csv"


def risk_metrics(values):
    """Hourly simple returns; zero risk-free rate; no annualisation."""
    v = np.asarray(values, dtype=float)
    if v.ndim != 1 or len(v) < 3 or not np.isfinite(v).all() or (v <= 0).any():
        raise ValueError("Expected at least three positive finite valuations")
    returns = v[1:] / v[:-1] - 1
    volatility = float(returns.std(ddof=1))
    downside = float(np.sqrt(np.mean(np.minimum(returns, 0) ** 2)))
    mean = float(returns.mean())
    return {
        "total_return": float(v[-1] / v[0] - 1),
        "max_drawdown": float(np.max(1 - v / np.maximum.accumulate(v))),
        "hourly_volatility": volatility,
        "hourly_sharpe_rf0": mean / volatility if volatility > 0 else np.nan,
        "hourly_sortino_rf0": mean / downside if downside > 0 else np.nan,
    }


class TraceEnv:
    """Transparent proxy recording reset and step info for teacher evaluator."""

    def __init__(self, env):
        self.env = env
        self.rows = []
        self.episode = 0
        self.step_number = 0

    def _record(self, info, action, reward, terminated=False, truncated=False):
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

    def reset(self):
        obs, info = self.env.reset()
        self.episode += 1
        self.step_number = 0
        self._record(info, -1, 0.0)
        return obs, info

    def step(self, action):
        obs, reward, terminated, truncated, info = self.env.step(action)
        self.step_number += 1
        self._record(info, int(action), reward, terminated, truncated)
        return obs, reward, terminated, truncated, info

    def get_metrics(self):
        return self.env.get_metrics()


def summarize_trace(trace, evaluation):
    risks, actions, summaries = [], [], []
    for ep, g in trace.groupby("episode", sort=True):
        g = g.sort_values("step")
        result = evaluation.loc[evaluation["episode"] == ep].iloc[0]
        n = int(result["steps"])
        if len(g) != n + 1 or not np.array_equal(g["step"], np.arange(n + 1)):
            raise ValueError("Invalid trace length or step sequence")
        if not (g["date_utc"].diff().iloc[1:] == pd.Timedelta(hours=1)).all():
            raise ValueError("Non-hourly trace")
        if not np.isfinite(
            g[
                [
                    "price",
                    "portfolio_value",
                    "target_position",
                    "real_position",
                    "reward",
                ]
            ].to_numpy()
        ).all():
            raise ValueError("Non-finite trace")
        if g.iloc[0]["action"] != -1:
            raise ValueError("Missing reset row")
        if not g.iloc[-1]["truncated"] or g["terminated"].any():
            raise ValueError("Unexpected episode ending")
        if g.iloc[:-1]["truncated"].any():
            raise ValueError("Early truncation")
        selected = g.iloc[1:]
        if not selected["action"].isin(range(len(POSITIONS))).all():
            raise ValueError("Invalid action")
        np.testing.assert_allclose(
            selected["target_position"], [POSITIONS[a] for a in selected["action"]]
        )
        for name, col, expected in [
            ("DDQN", "portfolio_value", result["portfolio_return"]),
            ("Market", "price", result["market_return"]),
        ]:
            metrics = risk_metrics(g[col])
            # Teacher metrics are rounded to two decimal percentage points.
            if abs(metrics["total_return"] - expected) > 0.000050001:
                raise ValueError("Trace and teacher return disagree")
            risks.append({"episode": ep, "series": name, **metrics})
        np.testing.assert_allclose(selected["reward"].sum(), result["total_reward"])
        delta = g["target_position"].diff().iloc[1:].abs()
        summaries.append(
            {
                "episode": ep,
                "steps": n,
                "initial_position": g.iloc[0]["target_position"],
                "mean_target_position": selected["target_position"].mean(),
                "mean_real_position_at_hour_start": g.iloc[:-1]["real_position"].mean(),
                "mean_absolute_real_position_at_hour_start": (
                    g.iloc[:-1]["real_position"].abs().mean()
                ),
                "position_changes": int((delta > 0).sum()),
                "sum_absolute_target_position_changes": delta.sum(),
            }
        )
        for action, position in enumerate(POSITIONS):
            count = int((selected["action"] == action).sum())
            actions.append(
                {
                    "episode": ep,
                    "action": action,
                    "position": position,
                    "count": count,
                    "fraction": count / n,
                }
            )
    return pd.DataFrame(risks), pd.DataFrame(actions), pd.DataFrame(summaries)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--period", required=True, choices=["V4", "official"])
    args = parser.parse_args(argv)
    official = args.period == "official"
    output = ROOT / "results" / "analysis" / args.period
    if output.exists():
        raise FileExistsError(output)
    source = OFFICIAL if official else FINAL / "evaluation_smoke.csv"
    source_bytes = source.read_bytes()
    expected = pd.read_csv(source)
    check_results(expected, NUM_EPISODES)
    if not (expected["steps"] == 743).all():
        raise ValueError("Expected complete historical episodes")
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
    output.parent.mkdir(parents=True, exist_ok=True)
    try:
        with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
            dest = Path(tmp) / "diagnostics"
            dest.mkdir()
            reproduced = evaluate_agent(
                agent,
                proxy,
                num_episodes=NUM_EPISODES,
                max_steps=None,
                render=False,
                csv_path=dest / "reproduced_evaluation.csv",
            )
            check_results(reproduced, NUM_EPISODES)
            pd.testing.assert_frame_equal(
                expected,
                reproduced,
                check_dtype=False,
                check_exact=False,
                atol=1e-12,
                rtol=1e-9,
            )
            trace = pd.DataFrame(proxy.rows)
            risks, actions, behavior = summarize_trace(trace, reproduced)
            trace.to_csv(dest / "portfolio_history.csv", index=False)
            risks.to_csv(dest / "risk_metrics.csv", index=False)
            actions.to_csv(dest / "action_distribution.csv", index=False)
            behavior.to_csv(dest / "behavior_summary.csv", index=False)
            if not all(
                torch.equal(v, agent.q_network.state_dict()[k])
                for k, v in before.items()
            ):
                raise RuntimeError("Weights changed")
            if source.read_bytes() != source_bytes:
                raise RuntimeError("Original CSV changed")
            if (
                hashlib.sha256((FINAL / "dqn.pt").read_bytes()).hexdigest()
                != MODEL_HASH
            ):
                raise RuntimeError("Model changed")
            if output.exists():
                raise FileExistsError(output)
            dest.rename(output)
    finally:
        env.close()
    print(risks.to_string(index=False))
    print(behavior.to_string(index=False))
    print("FROZEN MODEL DIAGNOSTICS OK:", output)


if __name__ == "__main__":
    main()

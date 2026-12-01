"""Rejouer les politiques sur leurs fenêtres internes et réconcilier la comptabilité."""

import gzip
import io
from pathlib import Path

import numpy as np
import pandas as pd
import torch

from src.analyze_costs import reconcile
from src.analyze_feature_engineering_diagnostics import load_agent
from src.analyze_final import risk_metrics
from src.rl_trading.diagnostics import (
    _replay_episode,
    _verify_replay_against_history,
    validate_risk_ratios,
)
from src.rl_trading.io import require, sha256_file
from src.run_combined_experiment import ROOT
from src.trading_env import make_env

TRACE_COLUMNS = [
    "run_id",
    "step",
    "date_utc",
    "target_position",
    "real_position_before",
    "value_after",
    "holding_pnl",
    "commission",
    "interest_effect",
    "net_change",
    "gross_notional",
    "turnover",
    "reconciliation_error",
]


def read_action_counts(row, n_actions):
    # Les colonnes partagées entre espaces de cinq et sept actions contiennent
    # des entiers sérialisés par pandas sous la forme « 694.0 ».
    counts = {}
    for action in range(n_actions):
        key = f"action_{action}_count"
        count = float(row[key])
        require(count.is_integer() and count >= 0, f"Effectif invalide {key}")
        counts[key] = int(count)
    return counts


def diagnose(row):
    """Réconcilier chaque ordre avec la trajectoire effectivement validée."""
    run_id = row["run_id"]
    positions = [float(p) for p in row["positions"].split(",")]
    row = {**row, **read_action_counts(row, len(positions))}
    model_run = row["model_run"]
    path = ROOT / "models" / model_run / "dqn.pt"
    require(sha256_file(path) == row["sha256"], f"Empreinte invalide {run_id}")
    env = make_env(
        "validation",
        window=row["window"],
        positions=positions,
        feature_set=row["feature_set"],
    )
    try:
        agent = load_agent(
            model_run, row["seed"], positions, env.observation_space.shape[0]
        )
        replay = _replay_episode(
            agent,
            env,
            seed=row["seed"],
            positions=positions,
            metadata={"run_id": run_id},
            run_id=run_id,
        )
        metrics = env.unwrapped.get_metrics()
        displayed = float(metrics["Portfolio Return"].strip("%")) / 100
        market = float(metrics["Market Return"].strip("%")) / 100
        _verify_replay_against_history(
            replay,
            row,
            actual_return=displayed,
            market_return=market,
            n_actions=len(positions),
            run_id=run_id,
            recompute=False,
        )
    finally:
        env.close()
    trace = replay["frame"]
    risk = risk_metrics(replay["values"])
    validate_risk_ratios(replay["values"], risk, run_id=run_id)
    reconcile(risk["total_return"], row["exact_portfolio_return"])
    reconcile(risk["max_drawdown"], row["max_drawdown"])
    fees = trace["commission"].sum()
    holding = trace["holding_pnl"].sum()
    interest = trace["interest_effect"].sum()
    pnl = replay["values"][-1] - replay["initial_value"]
    reconcile(pnl, holding - fees + interest)
    target = trace["target_position"]
    exact_market = replay["prices"][-1] / replay["prices"][0] - 1
    summary = {
        "run_id": run_id,
        "experiment": row["experiment"],
        "window": row["window"],
        "seed": row["seed"],
        "model_run": model_run,
        "return_pct": 100 * risk["total_return"],
        "market_pct": 100 * exact_market,
        "excess_pct": 100 * (risk["total_return"] - exact_market),
        "drawdown_pct": 100 * risk["max_drawdown"],
        "hourly_volatility_pct": 100 * risk["hourly_volatility"],
        "hourly_sharpe_rf0": risk["hourly_sharpe_rf0"],
        "hourly_sortino_rf0": risk["hourly_sortino_rf0"],
        "fees_usdt": fees,
        "holding_pnl_usdt": holding,
        "interest_usdt": interest,
        "net_pnl_usdt": pnl,
        "gross_notional_usdt": trace["gross_notional"].sum(),
        "turnover": trace["turnover"].sum(),
        "changes": replay["action_changes"],
        "steps": len(trace),
        "net_exposure": target.mean(),
        "abs_exposure": target.abs().mean(),
        "cash_pct": 100 * (target == 0).mean(),
        "short_pct": 100 * (target < 0).mean(),
        "leveraged_long_pct": 100 * (target > 1).mean(),
        "dominant_action_pct": 100 * np.max(replay["counts"]) / len(trace),
        "max_accounting_error_usdt": trace["reconciliation_error"].abs().max(),
    }
    return trace[TRACE_COLUMNS], summary


def collect_financial(rows: pd.DataFrame, output: Path) -> pd.DataFrame:
    """Écrire progressivement le grand livre compressé dans le dossier préparé."""
    torch.set_num_threads(1)
    summaries = []
    with (
        (output / "transactions.csv.gz").open("xb") as file,
        gzip.GzipFile(filename="", mode="wb", fileobj=file, mtime=0) as compressed,
        io.TextIOWrapper(compressed, encoding="utf-8", newline="") as stream,
    ):
        for index, row in enumerate(rows.to_dict("records")):
            trace, summary = diagnose(row)
            trace.to_csv(stream, index=False, header=index == 0, lineterminator="\n")
            summaries.append(summary)
            if (index + 1) % 24 == 0:
                print(f"Diagnostics {index + 1}/{len(rows)}", flush=True)
    return pd.DataFrame(summaries)

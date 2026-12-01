"""Clôture E14bis à poids gelés sur les seules fenêtres internes."""

import argparse
import json
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory

import matplotlib
import numpy as np
import pandas as pd
import torch

from src.analyze_costs import reconcile
from src.analyze_feature_engineering_diagnostics import load_agent
from src.rl_trading.io import atomic_output_dir, require, sha256_file, write_json
from src.run_combined_batch import verify_completed
from src.run_combined_experiment import OUTPUT, ROOT
from src.trading_env import make_env
from studies.combined_audit import frozen_snapshot
from studies.execute_post_e16 import (
    checksum,
    manifest,
    replay_financial,
    verify_protocol,
)
from studies.frozen_policies import FrozenPolicy
from studies.prepare_post_e16 import DEST
from studies.stats_post_e16 import analyze

matplotlib.use("Agg")
from matplotlib import pyplot as plt

EXEC = DEST / "execution"


def audit_models(plan):
    rows = []
    for row in plan.to_dict("records"):
        record = verify_completed(row)
        require(record is not None, f"Poids manquant {row['run_id']}")
        history = pd.read_csv(ROOT / "results" / row["run_id"] / "training.csv")
        require(
            (history.episode_steps.cumsum() == history.global_step).all()
            and history.global_step.iloc[-1] == record["training_steps"]
            and history.updates.iloc[-1] == record["updates"],
            f"Journal incohérent {row['run_id']}",
        )
        rows.append(record)
    models = pd.DataFrame(rows)
    saved = pd.read_csv(EXEC / "entrainements.csv")
    reconstructed = pd.read_csv(StringIO(models.to_csv(index=False)))
    pd.testing.assert_frame_equal(reconstructed, saved, check_exact=True)
    require(models.sha256.nunique() == len(rows), "Poids dupliqués")
    return models.set_index("run_id")


def audit_episodes(plan, models):
    folder = EXEC / "episodes"
    require(
        {p.stem for p in folder.glob("*.json")} == set(plan.evaluation_id),
        "Inventaire des épisodes différent du plan",
    )
    episodes = []
    for row in plan.to_dict("records"):
        entry = json.loads((folder / f"{row['evaluation_id']}.json").read_bytes())
        rec = entry["result"]
        require(checksum(rec) == entry["sha256"], "Empreinte épisode")
        require(all(rec[k] == v for k, v in row.items()), "Identité épisode")
        require(rec["weight_sha256"] == models.loc[row["model_run"], "sha256"], "Poids")
        episodes.append(rec)
    finance = pd.DataFrame(episodes)
    saved = pd.read_csv(EXEC / "finances.csv", dtype={"code": str})
    pd.testing.assert_frame_equal(finance, saved)
    with TemporaryDirectory() as tmp:
        report = analyze(finance, Path(tmp))
        for name in ("analyse.json", "paires.csv", "par_seed.csv", "par_window.csv"):
            require(
                (Path(tmp) / name).read_bytes().splitlines()
                == (EXEC / name).read_bytes().splitlines(),
                f"Agrégat divergent {name}",
            )
    return finance, report


def financial_trace(agent, env, seed, positions):
    replay = replay_financial(agent, env, seed, positions)
    tr = replay["frame"]
    values = np.asarray(replay["values"])
    net = values[-1] - values[0]
    interest = tr.interest_effect.sum()
    holding = tr.holding_pnl.sum()
    fees = tr.commission.sum()
    reconcile(net, holding - fees + interest)
    return {
        "return_pct": 100 * (values[-1] / values[0] - 1),
        "drawdown_pct": 100.0
        if replay["terminated"]
        else 100 * np.max(1 - values / np.maximum.accumulate(values)),
        "fees_usdt": fees,
        "turnover": tr.turnover.sum(),
        "interest_effect_usdt": interest,
        "holding_pnl_usdt": holding,
        "net_pnl_usdt": net,
        "net_exposure": tr.target_position.mean(),
        "abs_exposure": tr.target_position.abs().mean(),
        "max_accounting_error": tr.reconciliation_error.abs().max(),
        "steps": len(tr),
        "terminated": bool(replay["terminated"]),
    }


def audit_finance(finance, models):
    rows = []
    for rec in finance.itertuples(index=False):
        model = models.loc[rec.model_run]
        positions = [float(p) for p in model.positions.split(",")]
        env = make_env(
            "validation",
            window=rec.window,
            feature_set=model.feature_set,
            positions=positions,
        )
        try:
            agent = load_agent(
                rec.model_run, rec.seed, positions, env.observation_space.shape[0]
            )
            policy = (
                agent
                if rec.method == "glouton"
                else FrozenPolicy([agent.q_network], positions, rec.method)
            )
            metrics = financial_trace(policy, env, rec.seed, positions)
        finally:
            env.close()
        for key in metrics.keys() & set(rec._fields):
            reconcile(float(metrics[key]), float(getattr(rec, key)))
        rows.append(
            {
                "evaluation_id": rec.evaluation_id,
                "policy": f"{rec.code}/{rec.method}",
                "window": rec.window,
                "seed": rec.seed,
                **metrics,
            }
        )
    return pd.DataFrame(rows)


def figures(report, out):
    names = list(report)
    center = np.array([report[n]["moyennes"]["return_pct"] for n in names])
    lo, hi = np.array([report[n]["ic95"] for n in names]).T
    fig, ax = plt.subplots(figsize=(9, 4), layout="constrained")
    ax.errorbar(center, names, xerr=[center - lo, hi - center], fmt="o", capsize=4)
    ax.axvline(0, color="grey", lw=1)
    ax.invert_yaxis()
    ax.set(
        xlabel="Gain net apparié (points de rendement)",
        title="E14bis · Moyennes et IC bootstrap à 95 % par graine",
    )
    fig.savefig(out / "contrastes.png", dpi=160)
    plt.close(fig)
    primary = report[names[0]]
    fig, axes = plt.subplots(1, 3, figsize=(11, 4), sharey=True, layout="constrained")
    for ax, key, title in zip(
        axes,
        ["fenetres", "graines", "retraits"],
        ["Par fenêtre", "Par graine", "Après retrait de la graine"],
        strict=True,
    ):
        vals = primary[key]
        ax.bar(
            list(map(str, vals)),
            vals.values(),
            color=["#176d75" if v >= 0 else "#bd572c" for v in vals.values()],
        )
        ax.axhline(0, color="black", lw=0.8)
        ax.set_title(title)
    axes[0].set_ylabel("Gain net moyen (points)")
    fig.suptitle("E5d combiné moins E5d glouton · fenêtres internes V1\u2013V4")
    fig.savefig(out / "stabilite.png", dpi=160)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=DEST / "diagnostics")
    args = parser.parse_args()
    torch.set_num_threads(1)
    train, plan = verify_protocol()
    frozen = frozen_snapshot()
    for folder in (DEST, EXEC):
        require(
            json.loads((folder / "execution_manifest.json").read_bytes()) == manifest(),
            "Manifeste moteur",
        )
    models = audit_models(train)
    finance, report = audit_episodes(plan, models)
    audited = audit_finance(finance, models)
    with atomic_output_dir(args.output) as out:
        audited.to_csv(out / "attribution.csv", index=False)
        summary = audited.groupby("policy").mean(numeric_only=True).drop(columns="seed")
        groups = audited.groupby("policy").return_pct
        summary["median_return_pct"] = groups.median()
        summary["std_return_pct"] = groups.std()
        summary.to_csv(out / "politiques.csv")
        figures(report, out)
        write_json(
            out / "audit.json",
            {
                "models": len(models),
                "evaluations": len(audited),
                "interactions": int(models.training_steps.sum()),
                "updates": int(models.updates.sum()),
                "transitions": int(audited.steps.sum()),
                "bankruptcies": int(audited.terminated.sum()),
                "max_accounting_error_usdt": float(audited.max_accounting_error.max()),
                "historical_manifest": sha256_file(OUTPUT / "batch_manifest.json"),
                "historical_entries": len(
                    json.loads((OUTPUT / "batch_manifest.json").read_bytes())
                ),
                "frozen": frozen,
            },
        )


if __name__ == "__main__":
    main()

"""Vérifier et rejouer les douze paires E17 sur leurs validations internes."""

import argparse
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import torch

from src import train
from src.analyze_feature_engineering_diagnostics import load_agent
from src.rl_trading.io import (
    atomic_output_dir,
    read_json,
    require,
    sha256_file,
    write_json,
)
from src.run_combined_experiment import ROOT, build_args, load_frames
from src.trading_env import _make_env
from studies.close_post_e16 import financial_trace
from studies.combined_audit import frozen_snapshot
from studies.dueling_e17 import DuelingDDQNAgent
from studies.run_dueling_e17 import DEST, METRICS, paired_plan

SOURCES = (
    "studies/run_dueling_e17.py",
    "studies/dueling_e17.py",
    "studies/close_post_e16.py",
    "studies/execute_post_e16.py",
    "results/combined_optimization/batch_manifest.json",
    "docs/protocole-e17.md",
)
FINANCE = [*METRICS, "interest_effect_usdt", "holding_pnl_usdt", "net_pnl_usdt"]


def verify_cell(folder, row, ref, digest, sources):
    manifest = read_json(folder / "manifest.json")
    require(
        manifest["identity"]
        == {
            "row": row,
            "control": ref.model_run,
            "control_sha256": digest,
            "sources": sources,
        },
        f"Identité divergente {folder.name}",
    )
    files = ("config.json", "dqn.pt", "finance.json", "training.csv")
    require(
        manifest["files"] == {k: sha256_file(folder / k) for k in files},
        f"Empreintes divergentes {folder.name}",
    )
    history = pd.read_csv(folder / "training.csv")
    require(
        (history.episode_steps > 0).all()
        and history.episode_steps.cumsum().equals(history.global_step)
        and history.updates.is_monotonic_increasing
        and (history.global_step.iloc[-1], history.updates.iloc[-1]) == (80000, 19751),
        f"Budget divergent {folder.name}",
    )
    return manifest["files"]["dqn.pt"]


def replay_pair(folder, row, ref):
    args, positions = build_args(row)
    plan = train.validate_args(args, final_training=False)
    _, validation, start, end = load_frames(row)
    env = _make_env(validation, positions=positions)
    try:
        dim = env.observation_space.shape[0]
        agent = DuelingDDQNAgent(
            state_size=dim,
            n_actions=len(positions),
            device="cpu",
            seed=args.seed,
            **plan.agent_config,
            **plan.agent_v2_kwargs,
        )
        params = sum(p.numel() for p in agent.q_network.parameters())
        cfg = train.build_config(args, plan, final_training=False)
        cfg.update(
            architecture="dueling",
            train_start=start.isoformat(),
            train_end_exclusive=end.isoformat(),
            run_id=row["run_id"],
            parameters=params,
        )
        require(
            read_json(folder / "config.json") == cfg and params == 18568,
            f"Configuration divergente {folder.name}",
        )
        weights = torch.load(folder / "dqn.pt", weights_only=True, map_location="cpu")
        require(
            all(torch.isfinite(v).all() for v in weights.values()), "Poids invalides"
        )
        agent.q_network.load_state_dict(weights, strict=True)
        agent.q_network.eval()
        dueling = financial_trace(agent, env, args.seed, positions)
        control = load_agent(ref.model_run, args.seed, positions, dim)
        baseline = financial_trace(control, env, args.seed, positions)
    finally:
        env.close()
    saved = read_json(folder / "finance.json")
    require(
        set(saved) == set(dueling) | {"seconds"} and saved["seconds"] > 0,
        "Bilan financier incomplet",
    )
    for key, value in dueling.items():
        np.testing.assert_allclose(value, saved[key], atol=1e-9, rtol=0)
    mapping = {
        "interest_effect_usdt": "interest_usdt",
        "max_accounting_error": "max_accounting_error_usdt",
    }
    for key in [
        *FINANCE,
        "net_exposure",
        "abs_exposure",
        "steps",
        "max_accounting_error",
    ]:
        np.testing.assert_allclose(
            baseline[key], ref[mapping.get(key, key)], atol=1e-8, rtol=0
        )
    for result in (dueling, baseline):
        require(
            result["terminated"] or result["steps"] == len(validation) - 1,
            "Trajectoire incomplète",
        )
    return saved, baseline


def audit_tables(detailed):
    # Reconstruire tous les champs et agrégations du runner dans leur ordre d'origine.
    saved = pd.read_csv(DEST / "paires.csv")
    expected_columns = [
        "run_id",
        "window",
        "seed",
        "control",
        *METRICS,
        "interest_effect_usdt",
        "holding_pnl_usdt",
        "net_pnl_usdt",
        "net_exposure",
        "abs_exposure",
        "max_accounting_error",
        "steps",
        "terminated",
        "seconds",
        *["control_" + k for k in METRICS],
        *["delta_" + k for k in METRICS],
    ]
    require(list(saved.columns) == expected_columns, "Colonnes des paires divergentes")
    table = detailed.loc[:, saved.columns]
    pd.testing.assert_frame_equal(table, saved, rtol=0, atol=1e-8)
    deltas = [f"delta_{k}" for k in METRICS]
    metrics = ["return_pct", "control_return_pct", *deltas]
    summary = table[metrics].agg(["mean", "median", "std", "min", "max"])
    expected = {"synthese": summary.rename_axis("statistique").reset_index()}
    for key in ("seed", "window"):
        expected["par_" + key] = table.groupby(key)[metrics].mean().reset_index()
    for name, frame in expected.items():
        pd.testing.assert_frame_equal(
            frame, pd.read_csv(DEST / f"{name}.csv"), atol=1e-8, rtol=0
        )


def figures(data, out):
    plt.switch_backend("Agg")
    grid = data.pivot(index="window", columns="seed", values="delta_return_pct")
    fig, ax = plt.subplots(figsize=(6, 4), layout="constrained")
    limit = grid.abs().max().max()
    chart = ax.imshow(grid, cmap="RdBu", vmin=-limit, vmax=limit, aspect="auto")
    ax.set_xticks(range(len(grid.columns)), grid.columns)
    ax.set_yticks(range(len(grid)), grid.index)
    ax.set(xlabel="Graine", title="Gain net Dueling DDQN moins E10d")
    for (i, j), v in np.ndenumerate(grid.to_numpy()):
        ax.text(
            j,
            i,
            f"{v:+.2f}",
            ha="center",
            va="center",
            color="white" if abs(v) > limit * 0.52 else "black",
        )
    fig.colorbar(chart, ax=ax, label="Points de rendement")
    fig.savefig(out / "gains_apparies.png", dpi=180)
    plt.close(fig)
    means = data.groupby("window").mean(numeric_only=True)
    fig, ax = plt.subplots(figsize=(8, 4.2), layout="constrained")
    x = np.arange(len(means))
    for i, (key, label, sign) in enumerate(
        (
            ("holding_pnl_usdt", "Détention", 1),
            ("fees_usdt", "Commissions", -1),
            ("interest_effect_usdt", "Effet des intérêts", 1),
            ("net_pnl_usdt", "P&L net", 1),
        )
    ):
        ax.bar(x + (i - 1.5) * 0.20, sign * means["delta_" + key], 0.19, label=label)
    ax.axhline(0, color="black", lw=0.8)
    ax.set_xticks(x, means.index)
    ax.set(
        ylabel="Écart moyen (USDT sur 1 000)",
        title="Origine de l\u2019écart financier par fenêtre",
    )
    ax.legend(ncol=2)
    fig.savefig(out / "attribution_par_fenetre.png", dpi=180)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=DEST / "diagnostics")
    args = parser.parse_args()
    require(__debug__, "Assertions requises")
    torch.set_num_threads(1)
    protected = frozen_snapshot()
    sources = {k: sha256_file(ROOT / k) for k in SOURCES}
    pairs = paired_plan()
    require(
        {p.name for p in DEST.glob("E17_*")} == {r["run_id"] for r, _, _ in pairs},
        "Inventaire des cellules divergent",
    )
    records, weights = [], []
    for row, ref, digest in pairs:
        folder = DEST / row["run_id"]
        weights.append(verify_cell(folder, row, ref, digest, sources))
        observed, baseline = replay_pair(folder, row, ref)
        records.append(
            {
                "run_id": row["run_id"],
                "window": row["window"],
                "seed": row["seed"],
                "control": ref.model_run,
                **observed,
                **{"control_" + k: v for k, v in baseline.items()},
                **{"delta_" + k: observed[k] - baseline[k] for k in FINANCE},
            }
        )
    require(len(set(weights)) == 12, "Poids Dueling dupliqués")
    data = pd.DataFrame(records)
    audit_tables(data)
    with atomic_output_dir(args.output) as out:
        data.to_csv(out / "finances_appariees.csv", index=False)
        columns = [prefix + k for k in FINANCE for prefix in ("", "control_", "delta_")]
        for key in ("window", "seed"):
            data.groupby(key)[columns].mean().to_csv(out / f"finances_par_{key}.csv")
        data[columns].agg(["mean", "median", "std", "min", "max"]).to_csv(
            out / "statistiques.csv"
        )
        write_json(
            out / "audit.json",
            {
                "models": len(weights),
                "controls": len(pairs),
                "interactions": 12 * 80000,
                "updates": 12 * 19751,
                "historical_sources": sources,
                "frozen": protected,
                "steps_per_arm": [
                    int(data[k].sum()) for k in ("steps", "control_steps")
                ],
                "bankruptcies_per_arm": [
                    int(data[k].sum()) for k in ("terminated", "control_terminated")
                ],
                "max_accounting_error_usdt": data[
                    ["max_accounting_error", "control_max_accounting_error"]
                ]
                .max()
                .max(),
                "cell_seconds": data.seconds.sum(),
            },
        )
        figures(data, out)


if __name__ == "__main__":
    main()

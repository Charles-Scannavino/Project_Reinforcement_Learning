"""Analyser les nouvelles graines appariées du protocole E14bis enregistré."""

import json

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from src.rl_trading.io import atomic_output_dir, require, write_json
from src.run_combined_batch import verify_completed
from studies.combined_audit import WINDOWS, frozen_snapshot, verify_manifest
from studies.combined_financial import collect_financial
from studies.combined_stats import comparisons, paired, summarize
from studies.confirm_combined import ANCHORS, DEST, NEW_SEEDS, read_plan


def seed_interval(pairs):
    """Rééchantillonner une graine entière en gardant ses quatre mois ensemble."""
    grid = pairs.pivot(index="seed", columns="window", values="delta_return_pct")
    require(
        set(grid) == set(WINDOWS) and set(grid.index) == set(NEW_SEEDS),
        "Grille de confirmation incomplète",
    )
    require(grid.notna().all().all(), "Paire de confirmation absente")
    means = grid.mean(axis=1).sort_index().to_numpy()
    rng = np.random.default_rng(20261201)
    sampled = rng.choice(means, size=(10000, len(means)), replace=True)
    lo, hi = np.quantile(sampled.mean(axis=1), [0.025, 0.975])
    return float(lo), float(hi)


def confirmations(finance, protocol):
    main_code, base = protocol["comparaison_primaire"]
    pairs = paired(finance, f"E14bis_{base}")
    outcomes = []
    for exp, group in pairs.groupby("experiment"):
        if exp == f"E14bis_{base}":
            continue
        lo, hi = seed_interval(group)
        by_window = group.groupby("window").delta_return_pct.mean()
        eligible = (
            lo > 0
            and (by_window > 0).sum() >= 3
            and group.delta_drawdown_pct.mean() <= 0
            and group.delta_fees_usdt.mean() <= 0
        )
        primary = exp == f"E14bis_{main_code}"
        outcomes.append(
            {
                "experiment": exp,
                "primary": primary,
                "mean_gain_pp": group.delta_return_pct.mean(),
                "median_gain_pp": group.delta_return_pct.median(),
                "ci95_low_pp": lo,
                "ci95_high_pp": hi,
                "positive_windows": int((by_window > 0).sum()),
                "delta_drawdown_pp": group.delta_drawdown_pct.mean(),
                "delta_fees_usdt": group.delta_fees_usdt.mean(),
                "decision": ("confirmé" if eligible else "critères non atteints")
                if primary
                else "descriptif",
            }
        )
    return pd.DataFrame(outcomes)


def plot_confirmation(outcomes, folder):
    fig, ax = plt.subplots(figsize=(8, 4), layout="constrained")
    for i, row in enumerate(outcomes.itertuples()):
        color = "#085e58" if row.primary else "#75858b"
        ax.plot([row.ci95_low_pp, row.ci95_high_pp], [i, i], lw=3, color=color)
        ax.scatter(row.mean_gain_pp, i, color=color, s=45)
    ax.axvline(0, color="grey", lw=1)
    ax.set_yticks(range(len(outcomes)), outcomes.experiment)
    ax.set(
        xlabel="Gain net apparié face à E5d (points)",
        title="Nouvelles graines · IC conditionnel aux quatre mois",
    )
    fig.savefig(folder / "confirmation_par_graines.png", dpi=160, bbox_inches="tight")
    plt.close(fig)


def main():
    before = frozen_snapshot()
    verify_manifest()
    plan, protocol = read_plan()
    records = [verify_completed(row) for row in plan.to_dict("records")]
    require(all(row is not None for row in records), "Poids de confirmation manquants")
    rows = pd.DataFrame(records)
    progress = pd.read_csv(DEST / "progress.csv")
    require(
        progress.run_id.is_unique and set(rows.run_id) == set(progress.run_id),
        "Progression de confirmation incohérente",
    )
    with atomic_output_dir(DEST / "diagnostics") as out:
        finance = collect_financial(rows, out)
        finance.to_csv(out / "financial_runs.csv", index=False)
        for k, keys in {
            "global": ["experiment"],
            "by_window": ["experiment", "window"],
            "by_seed": ["experiment", "seed"],
        }.items():
            summarize(finance, keys).to_csv(out / f"financial_{k}.csv", index=False)
        details, summary = comparisons(
            finance, {f"E14bis_{v}": k for k, v in ANCHORS.items()}
        )
        details.to_csv(out / "paired_runs.csv", index=False)
        summary.to_csv(out / "paired_references.csv", index=False)
        outcomes = confirmations(finance, protocol)
        outcomes.to_csv(out / "confirmation.csv", index=False)
        plot_confirmation(outcomes, out)
        audit = {
            "runs": len(rows),
            "interactions": int(rows.training_steps.sum()),
            "training_seconds": float(rows.elapsed_seconds.sum()),
            "validation_transitions": int(finance.steps.sum()),
            "official_sha256_worktree": before,
        }
        require(frozen_snapshot() == before, "Artefacts officiels modifiés")
        write_json(out / "audit.json", audit)
    print(outcomes.to_string(index=False))
    print(json.dumps(audit, ensure_ascii=False))


if __name__ == "__main__":
    main()

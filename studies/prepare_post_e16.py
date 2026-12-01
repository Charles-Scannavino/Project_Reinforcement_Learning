"""Figer le plan E14bis après E16, sans lancer de modèle ni de simulation."""

import itertools
from pathlib import Path

import pandas as pd

from src.rl_trading.io import atomic_output_dir, require, sha256_file, write_json
from src.run_combined_experiment import OUTPUT, ROOT
from studies.combined_audit import WINDOWS, frozen_snapshot, verify_manifest
from studies.confirm_combined import NEW_SEEDS, create_plan

DEST = ROOT / "results" / "confirmation_post_e16"
WEIGHTS = {"E5d": "00000", "E10d": "01000", "combinaison": "11010"}
POLICIES = (
    ("00000", "glouton"),
    ("00000", "combine"),
    ("00000", "confirmation"),
    ("01000", "glouton"),
    ("11010", "glouton"),
    ("11010", "seuil"),
)


def plans(raw):
    training = create_plan(raw, WEIGHTS)
    for column in ("experiment", "run_id"):
        training[column] = training[column].str.replace(
            "E14bis_", "E14bis2_", regex=False
        )
    rows = []
    for (code, method), window, seed in itertools.product(POLICIES, WINDOWS, NEW_SEEDS):
        run = f"E14bis2_{code}_{window}_seed{seed}"
        rows.append(
            {
                "code": code,
                "method": method,
                "window": window,
                "seed": seed,
                "model_run": run,
                "evaluation_id": f"{run}_{method}",
            }
        )
    evaluation = pd.DataFrame(rows)
    require(len(training) == training.run_id.nunique() == 84, "Budget d'entraînement")
    require(
        len(evaluation) == evaluation.evaluation_id.nunique() == 168, "Budget financier"
    )
    require(set(evaluation.model_run) == set(training.run_id), "Poids sans politique")
    return training, evaluation


def main():
    verify_manifest()
    before = frozen_snapshot()
    raw = pd.read_csv(OUTPUT / "experiment_plan.csv", keep_default_na=False)
    training, evaluation = plans(raw)
    files = [
        Path(__file__),
        ROOT / "docs/protocole-e14bis-apres-e16.md",
        ROOT / "studies/confirm_combined.py",
        ROOT / "studies/frozen_policies.py",
        OUTPUT / "batch_manifest.json",
        OUTPUT / "experiment_plan.csv",
        OUTPUT / "diagnostics/financial_global.csv",
        ROOT / "results/e15_frozen/analysis/paired.csv",
        ROOT / "results/e16_frozen/analysis/paired.csv",
        ROOT / "results/e16_frozen/comparaison_e15/global.csv",
    ]
    with atomic_output_dir(DEST) as out:
        training.to_csv(out / "entrainements.csv", index=False)
        evaluation.to_csv(out / "politiques.csv", index=False)
        protocol = {
            "phase": "E14bis post-E16",
            "seeds": NEW_SEEDS,
            "windows": WINDOWS,
            "weights": WEIGHTS,
            "policies": POLICIES,
            "primary": ["00000/combine", "00000/glouton"],
            "training_jobs": len(training),
            "financial_episodes": len(evaluation),
            "interactions": 80000 * len(training),
            "updates": 19751 * len(training),
            "bootstrap_seed": 20261201,
            "bootstrap_draws": 10000,
            "sources_sha256": {
                p.relative_to(ROOT).as_posix(): sha256_file(p) for p in files
            },
            "plans_sha256": {p.name: sha256_file(p) for p in out.glob("*.csv")},
        }
        write_json(out / "protocole.json", protocol)
        require(frozen_snapshot() == before, "Gel modifié")
    print(
        f"Plan proposé : {len(training)} entraînements, {len(evaluation)} évaluations."
    )


if __name__ == "__main__":
    main()

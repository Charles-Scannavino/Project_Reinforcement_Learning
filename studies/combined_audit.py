"""Vérification indépendante du plan factoriel et des résultats publiés par E14."""

import itertools
import json
import subprocess

import numpy as np
import pandas as pd

from src.rl_trading.io import require, sha256_file
from src.run_combined_batch import FACTORS, verify_completed
from src.run_combined_experiment import OUTPUT, PROTECTED, ROOT, compare_weights

WINDOWS = ("V1", "V2", "V3", "V4")
SEEDS = (42, 43, 44)
REFERENCES = {
    "00000": "E5d",
    "10000": "E9d",
    "01000": "E10d",
    "00010": "E11i",
    "00100": "E12d",
    "00001": "E13j",
}


def frozen_snapshot():
    """Contrôler le gel Git et relever les empreintes des fichiers locaux."""
    paths = [*PROTECTED, "src/teacher_evaluator.py"]
    for path in paths:
        frozen = subprocess.check_output(["git", "show", f"10ce550:{path}"], cwd=ROOT)
        current = (ROOT / path).read_bytes()
        if path.endswith(".pt"):
            require(current == frozen, f"Poids officiel modifié {path}")
            continue
        current = current.replace(b"\r\n", b"\n")
        if path == "src/teacher_evaluator.py":
            # Le commit cba78f0 a uniquement enrichi la docstring du module.
            current = current[current.index(b"def evaluate_agent(") :]
            frozen = frozen[frozen.index(b"def evaluate_agent(") :]
        require(current == frozen, f"Artefact du gel modifié {path}")
    return {p: sha256_file(ROOT / p) for p in paths}


def verify_manifest():
    recorded = json.loads((OUTPUT / "batch_manifest.json").read_bytes())
    inputs = {(p.relative_to(ROOT)).as_posix() for p in (ROOT / "src").rglob("*.py")}
    inputs.update(
        f"data/processed/{name}.pkl"
        for name in (
            "train",
            "train_inner",
            "validation",
            "train_e12_volatility",
        )
    )
    inputs.update(
        f"results/combined_optimization/{name}.csv"
        for name in (
            "experiment_plan",
            "historical_audit",
            "reproduction_controls",
        )
    )
    require(set(recorded) == inputs, "Périmètre du manifeste différent")
    for path, digest in recorded.items():
        require(sha256_file(ROOT / path) == digest, f"Manifeste incohérent {path}")
    return len(recorded)


def verify_grid(plan):
    codes = ["".join(bits) for bits in itertools.product("01", repeat=5)]
    expected = set(itertools.product(codes, WINDOWS, SEEDS))
    labels = plan["experiment"].str.removeprefix("E14_")
    observed = set(zip(labels, plan["window"], plan["seed"], strict=True))
    require(len(plan) == len(expected) and observed == expected, "Plan incomplet")
    require(plan.run_id.is_unique, "Identifiants dupliqués")
    const = {
        "algorithm": "ddqn",
        "steps": 80000,
        "lr": 0.0001,
        "hidden_size": 128,
        "buffer_size": 50000,
        "batch_size": 64,
        "learning_starts": 1000,
        "train_freq": 4,
        "epsilon_decay_steps": 40000,
        "epsilon_min": 0.1,
        "turnover_penalty": 0.0,
        "replay": "uniform",
        "policy": "Last",
        "device": "cpu",
    }
    for key, value in const.items():
        require(plan[key].eq(value).all(), f"Paramètre fixe incohérent {key}")
    options = [
        ("gamma", 0.99, 0.995),
        ("positions", "-1,0,0.5,1,2", "-1,-0.5,0,0.25,0.5,0.75,1"),
        ("feature_set", "base", "e12_volatility"),
        ("target_update_freq", 250, 1000),
        ("training_mode", "expanding", "rolling_six_months"),
    ]
    for i, (key, off, on) in enumerate(options):
        bits = labels.str[i].astype(int)
        require(plan[FACTORS[i]].eq(bits).all(), f"Facteur mal codé {key}")
        require(
            np.array_equal(plan[key], np.where(bits, on, off)),
            f"Niveaux invalides {key}",
        )
    require(
        plan.historical_candidate.eq(labels.map(REFERENCES).fillna("")).all(),
        "Références historiques incohérentes",
    )


def verify_models(plan, progress):
    audit = pd.read_csv(OUTPUT / "historical_audit.csv").set_index("run_id")
    controls = pd.read_csv(OUTPUT / "reproduction_controls.csv").set_index("run_id")
    require(
        audit.index.is_unique and len(audit) == 72 and audit.compatible.all(),
        "Audit historique incomplet",
    )
    require(
        controls.index.is_unique and len(controls) == 6 and controls.compatible.all(),
        "Contrôles historiques incomplets",
    )
    runs = progress.set_index("run_id")
    for row in plan.to_dict("records"):
        key = row["run_id"]
        rec = runs.loc[key]
        model = ROOT / "models" / rec.model_run / "dqn.pt"
        require(sha256_file(model) == rec.sha256, f"Empreinte invalide {key}")
        if row["historical_candidate"]:
            hist = audit.loc[key]
            require(
                rec.source == "historical"
                and hist.sha256 == rec.sha256
                and rec.model_run == hist.historical_run,
                f"Provenance invalide {key}",
            )
            require(
                abs(hist.return_pct - 100 * rec.exact_portfolio_return) < 0.0002,
                f"Rendement historique invalide {key}",
            )
            if row["window"] == "V4" and row["seed"] == 42:
                ctrl = controls.loc[key]
                require(
                    ctrl.identical_weights
                    and ctrl.historical_run == rec.model_run
                    and compare_weights(ROOT / "models" / key / "dqn.pt", model),
                    f"Contrôle de reproduction invalide {key}",
                )
        else:
            checked = verify_completed(row)
            require(
                checked is not None and rec.model_run == key and rec.source == "new",
                f"Modèle manquant {key}",
            )
            require(checked["sha256"] == rec.sha256, f"Empreinte indépendante {key}")
        training = pd.read_csv(ROOT / "results" / rec.model_run / "training.csv").iloc[
            -1
        ]
        require(
            training.global_step == rec.training_steps == 80000
            and training.updates == rec.updates == 19751,
            f"Budget invalide {key}",
        )


def audit_e14():
    inputs = verify_manifest()
    plan = pd.read_csv(OUTPUT / "experiment_plan.csv", keep_default_na=False)
    verify_grid(plan)
    progress = pd.read_csv(OUTPUT / "progress.csv", keep_default_na=False)
    require(
        progress.run_id.is_unique and set(progress.run_id) == set(plan.run_id),
        "Progression incomplète",
    )
    require(
        progress.source.value_counts().to_dict() == {"new": 312, "historical": 72},
        "Sources incohérentes",
    )
    expected = (
        plan.rename(columns={"steps": "training_steps"})
        .set_index("run_id")
        .sort_index()
    )
    actual = progress.set_index("run_id").sort_index()
    pd.testing.assert_frame_equal(actual[expected.columns], expected, check_dtype=False)
    verify_models(plan, progress)
    summary = pd.read_csv(OUTPUT / "run_summary.csv", keep_default_na=False).set_index(
        "run_id"
    )
    pd.testing.assert_frame_equal(
        summary.sort_index()[actual.columns], actual, check_dtype=False
    )
    return progress, {
        "manifest_entries": inputs,
        "grid_cells": len(progress),
        "configurations": 32,
        "windows": list(WINDOWS),
        "seeds": list(SEEDS),
        "historical": 72,
        "new": 312,
        "control_models": 6,
        "validated_transitions": int(progress.steps.sum()),
        "training_interactions_new": int(
            progress.query("source == 'new'").training_steps.sum()
        ),
        "seconds_new_models": float(progress.elapsed_seconds.sum()),
        "official_sha256_worktree": frozen_snapshot(),
    }

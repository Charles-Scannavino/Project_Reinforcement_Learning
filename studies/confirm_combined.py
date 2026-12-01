"""Confirmer les résultats sur V1 à V4 avec de nouvelles graines appariées."""

import argparse
import itertools
import json
from contextlib import redirect_stdout
from time import perf_counter

import pandas as pd
import torch

from src.rl_trading.io import atomic_output_dir, require, sha256_file, write_json
from src.run_combined_batch import atomic_csv, verify_completed
from src.run_combined_experiment import OUTPUT, ROOT, run
from studies.combined_audit import (
    WINDOWS,
    frozen_snapshot,
    verify_grid,
    verify_manifest,
)

DEST = ROOT / "results" / "combined_confirmation"
NEW_SEEDS = tuple(range(45, 52))
ANCHORS = {"E5d": "00000", "E10d": "01000"}


def shortlist(summary):
    """Deux profils au maximum, parmi les combinaisons inédites à plusieurs facteurs."""
    table = summary.copy()
    table["code"] = table.experiment.str.split("_").str[-1]
    require(table.code.is_unique and len(table) == 32, "Classement E14 incomplet")
    table = table.set_index("code")
    baseline = table.loc["00000"]
    new = table.loc[[code for code in table.index if code.count("1") >= 2]]
    eligible = new.loc[
        (new.median_return_pct > 0)
        & (new.mean_return_pct > 0)
        & (new.mean_drawdown_pct <= baseline.mean_drawdown_pct)
    ]
    robust = eligible.loc[
        (eligible.positive_windows >= 3)
        & (eligible.mean_fees_usdt <= baseline.mean_fees_usdt)
    ]
    robust = robust.sort_values(
        ["worst_window_pct", "median_return_pct", "experiment"],
        ascending=[False, False, True],
    )
    chosen = dict(ANCHORS)
    if not robust.empty:
        chosen["robuste"] = robust.index[0]
    upside = eligible.loc[
        (eligible.positive_windows >= 2)
        & (eligible.mean_fees_usdt <= 2 * baseline.mean_fees_usdt)
        & (~eligible.index.isin(chosen.values()))
    ]
    upside = upside.sort_values(
        ["mean_return_pct", "median_return_pct", "experiment"],
        ascending=[False, False, True],
    )
    if not upside.empty:
        chosen["rendement"] = upside.index[0]
    return chosen


def create_plan(raw, chosen):
    verify_grid(raw)
    templates = raw.loc[raw.seed == 42].set_index(["experiment", "window"])
    rows = []
    for seed, window, code in itertools.product(NEW_SEEDS, WINDOWS, chosen.values()):
        row = templates.loc[(f"E14_{code}", window)].to_dict()
        experiment = f"E14bis_{code}"
        rows.append(
            {
                **row,
                "experiment": experiment,
                "window": window,
                "seed": seed,
                "run_id": f"{experiment}_{window}_seed{seed}",
                "historical_candidate": "",
            }
        )
    return pd.DataFrame(rows)[raw.columns]


def prepare():
    verify_manifest()
    source = OUTPUT / "diagnostics" / "financial_global.csv"
    raw = pd.read_csv(OUTPUT / "experiment_plan.csv", keep_default_na=False)
    chosen = shortlist(pd.read_csv(source))
    plan = create_plan(raw, chosen)
    timings = (
        pd.read_csv(OUTPUT / "progress.csv").query("source == 'new'").elapsed_seconds
    )
    with atomic_output_dir(DEST) as out:
        plan.to_csv(out / "experiment_plan.csv", index=False)
        primary = chosen.get("robuste", ANCHORS["E10d"])
        protocol = {
            "phase": "E14bis",
            "graines": NEW_SEEDS,
            "fenetres": WINDOWS,
            "configurations": chosen,
            "comparaison_primaire": [primary, "00000"],
            "critere_primaire": (
                "Gain net moyen apparié face à E5d sur quatre fenêtres équipondérées. "
                "Borne inférieure de l'IC à 95 % positive, gain moyen positif dans "
                "au moins trois fenêtres, drawdown et commissions moyens au plus "
                "égaux à E5d. À défaut de candidat robuste, confirmer E10d."
            ),
            "incertitude": (
                "Bootstrap percentile, 10 000 tirages de sept graines avec remise. "
                "Chaque graine conserve les quatre mois et tous les agents. "
                "RNG 20261201. IC conditionnel aux quatre marchés exploités."
            ),
            "secondaires": (
                "Médianes, écarts-types, résultats par graine et fenêtre, "
                "comparaison à E10d, expositions, frais, drawdowns et turnover."
            ),
            "arret": (
                "Budget fixe sans arrêt pour performance. Conserver toute faillite. "
                "Documenter un échec technique et conserver toutes les paires."
            ),
            "budget": {
                "entrainements": len(plan),
                "interactions": 80000 * len(plan),
                "updates": 19751 * len(plan),
                "cpu_threads": 1,
                "heures_estimees": len(plan) * float(timings.mean()) / 3600,
                "heures_scenario_p90": len(plan) * float(timings.quantile(0.9)) / 3600,
            },
            "source_e14_sha256": sha256_file(source),
            "manifeste_e14_sha256": sha256_file(OUTPUT / "batch_manifest.json"),
            "plan_sha256": sha256_file(out / "experiment_plan.csv"),
        }
        write_json(out / "protocole.json", protocol)
        (out / "logs").mkdir()
    print(json.dumps(protocol, indent=2, ensure_ascii=False))


def read_plan():
    protocol = json.loads((DEST / "protocole.json").read_bytes())
    path = DEST / "experiment_plan.csv"
    require(sha256_file(path) == protocol["plan_sha256"], "Plan E14bis modifié")
    require(
        sha256_file(OUTPUT / "batch_manifest.json") == protocol["manifeste_e14_sha256"],
        "Manifeste E14 modifié",
    )
    plan = pd.read_csv(path, keep_default_na=False)
    published = pd.read_csv(OUTPUT / "diagnostics" / "financial_global.csv")
    require(
        sha256_file(OUTPUT / "diagnostics" / "financial_global.csv")
        == protocol["source_e14_sha256"],
        "Sélection E14 modifiée",
    )
    require(
        shortlist(published) == protocol["configurations"],
        "Sélection E14bis incohérente",
    )
    raw = pd.read_csv(OUTPUT / "experiment_plan.csv", keep_default_na=False)
    expected = create_plan(raw, protocol["configurations"])
    pd.testing.assert_frame_equal(plan, expected, check_dtype=False)
    return plan, protocol


def execute():
    verify_manifest()
    before = frozen_snapshot()
    plan, _ = read_plan()
    torch.set_num_threads(1)
    records = []
    pending = []
    path = DEST / "progress.csv"
    for row in plan.to_dict("records"):
        record = verify_completed(row)
        if record is None:
            pending.append(row)
        else:
            records.append(record)
    if records:
        atomic_csv(pd.DataFrame(records), path)
    started = perf_counter()
    print(
        f"Reprise {len(records)}/{len(plan)} ; {len(pending)} à entraîner", flush=True
    )
    try:
        for index, row in enumerate(pending, 1):
            with (
                (DEST / "logs" / f"{row['run_id']}.log").open(
                    "a", encoding="utf-8"
                ) as log,
                redirect_stdout(log),
            ):
                run(row)
            record = verify_completed(row)
            require(record is not None, f"Sorties manquantes {row['run_id']}")
            records.append(record)
            atomic_csv(pd.DataFrame(records), path)
            elapsed = perf_counter() - started
            eta = (len(pending) - index) * elapsed / index / 60
            print(
                f"{row['run_id']} | {len(records)}/{len(plan)} | ETA {eta:.1f} min",
                flush=True,
            )
    finally:
        require(frozen_snapshot() == before, "Artefacts officiels modifiés")
    require(len(records) == len(plan), "Confirmation incomplète")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["prepare", "run"])
    action = parser.parse_args().action
    if action == "prepare":
        prepare()
    else:
        execute()


if __name__ == "__main__":
    main()

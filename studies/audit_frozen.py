"""Vérifier les sources, les appariements et les critères E15/E16 sans rejeu."""

import json

import numpy as np
import pandas as pd

from src.rl_trading.io import require, sha256_file
from src.run_combined_experiment import ROOT
from studies.combined_audit import frozen_snapshot, verify_manifest
from studies.evaluate_frozen import FINANCE, METRICS, design, protocol


def audit(phase):
    dest = ROOT / "results" / f"{phase.lower()}_frozen"
    spec = json.loads((dest / "protocol.json").read_bytes())
    require(spec == protocol(phase), "Sources du protocole modifiées")
    keys = ["members", "method", "window", "seed"]
    expected = {("+".join(c), m, w, s) for c, m, w, s in design(phase)}
    data = pd.read_csv(dest / "analysis/episodes.csv", dtype={"members": str})
    require(
        set(data[keys].itertuples(index=False, name=None)) == expected
        and len(data) == len(expected),
        "Épisodes manquants ou dupliqués",
    )
    singles = pd.read_csv(FINANCE).set_index(["experiment", "window", "seed"])
    inputs = pd.read_csv(ROOT / "results/combined_optimization/progress.csv").set_index(
        ["experiment", "window", "seed"]
    )
    saved = [json.loads(p.read_bytes()) for p in (dest / "episodes").glob("*.json")]
    indiv = pd.DataFrame(saved)[data.columns]
    pd.testing.assert_frame_equal(
        data.set_index(keys).sort_index(),
        indiv.set_index(keys).sort_index(),
        atol=1e-10,
        rtol=0,
    )
    pairs = pd.read_csv(
        dest / "analysis/paired.csv", dtype={"members": str, "reference": str}
    )
    pairs_key = [*keys, "reference"]
    expected_pairs = {
        (*block, ref) for block in expected for ref in block[0].split("+")
    }
    require(
        len(pairs) == len(expected_pairs)
        and set(pairs[pairs_key].itertuples(index=False, name=None)) == expected_pairs,
        "Appariements invalides",
    )
    index = [(f"E14_{r.reference}", r.window, r.seed) for r in pairs.itertuples()]
    for row in inputs.loc[list(set(index))].itertuples():
        require(
            sha256_file(ROOT / "models" / row.model_run / "dqn.pt") == row.sha256,
            f"Poids modifiés {row.model_run}",
        )
    baseline = singles.loc[index]
    trial = data.set_index(keys).loc[
        list(pairs[keys].itertuples(index=False, name=None))
    ]
    for metric in METRICS:
        ref = baseline[metric].to_numpy()
        observed = trial[metric].to_numpy()
        for column, values in (
            (metric, observed),
            (f"{metric}_ref", ref),
            (f"delta_{metric}", observed - ref),
        ):
            np.testing.assert_allclose(pairs[column], values, atol=1e-9, rtol=0)
    summary = pd.read_csv(
        dest / "analysis/summary.csv", dtype={"members": str, "reference": str}
    )
    contrasts = ["members", "method", "reference"]
    expected_contrasts = pairs[contrasts].drop_duplicates()
    pd.testing.assert_frame_equal(
        summary[contrasts].sort_values(contrasts).reset_index(drop=True),
        expected_contrasts.sort_values(contrasts).reset_index(drop=True),
    )
    primary = summary.loc[summary.primary, ["reference", "method"]].values.tolist()
    require(primary == [spec["primary"]], "Contraste primaire incohérent")
    for r in summary.itertuples():
        x = pairs.loc[
            (pairs.members == r.members)
            & (pairs.method == r.method)
            & (pairs.reference == r.reference)
        ]
        deltas = x.groupby("window").delta_return_pct.mean()
        eligible = (
            r.reference == r.members.split("+")[0]
            and x.delta_return_pct.mean() > 0
            and (deltas > 0).sum() >= 3
            and x.delta_drawdown_pct.mean() <= 0
            and x.delta_fees_usdt.mean() < 0
            and x.delta_turnover.mean() < 0
        )
        require(
            len(x) == 12 and bool(eligible) == r.eligible, "Admissibilité incohérente"
        )
    return len(data), len(index), int(data.steps.sum()), int(summary.eligible.sum())


def main():
    print("Artefacts gelés", len(frozen_snapshot()) - 1, "manifeste", verify_manifest())
    for phase in ("E15", "E16"):
        print(phase, audit(phase))


if __name__ == "__main__":
    main()

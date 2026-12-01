"""Auditer E14, réconcilier ses 384 trajectoires et publier ses diagnostics."""

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

from src.rl_trading.io import atomic_output_dir, require
from src.run_combined_experiment import OUTPUT
from studies.combined_audit import audit_e14, frozen_snapshot, verify_manifest
from studies.combined_figures import create_figures
from studies.combined_financial import collect_financial
from studies.combined_stats import export_tables


def verify_aggregates(finance, global_table, factors):
    ranked = (
        pd.read_csv(OUTPUT / "summary_global.csv").set_index("experiment").sort_index()
    )
    calculated = global_table.set_index("experiment").sort_index()
    pd.testing.assert_index_equal(ranked.index, calculated.index)
    for theirs, ours, scale in (
        ("mean_return_pct", "mean_return_pct", 1),
        ("median_return_pct", "median_return_pct", 1),
        ("std_return_pct", "std_return_pp", 1),
        ("worst_return_pct", "worst_return_pct", 1),
        ("mean_drawdown", "mean_drawdown_pct", 100),
    ):
        np.testing.assert_allclose(ranked[theirs] * scale, calculated[ours], atol=1e-9)
    windows = (
        pd.read_csv(OUTPUT / "summary_by_window.csv")
        .set_index(["experiment", "window"])
        .sort_index()
    )
    avgs = finance.groupby(["experiment", "window"]).return_pct.mean().sort_index()
    pd.testing.assert_index_equal(windows.index, avgs.index)
    np.testing.assert_allclose(windows.mean_return_pct, avgs, atol=1e-9)
    pub = pd.read_csv(OUTPUT / "factor_effects.csv").set_index("term").sort_index()
    got = factors.set_index("term").sort_index()
    pd.testing.assert_index_equal(got.index, pub.index)
    np.testing.assert_allclose(got.return_pct, pub.contrast_pp, atol=1e-9)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=OUTPUT / "diagnostics")
    args = parser.parse_args()
    rows, audit = audit_e14()
    print(f"{len(rows)} modèles et manifeste vérifiés.", flush=True)
    with atomic_output_dir(args.output) as stage:
        financial = collect_financial(rows, stage)
        require(
            int(financial.steps.sum()) == audit["validated_transitions"],
            "Nombre de transitions",
        )
        global_table, factors = export_tables(financial, rows, stage)
        verify_aggregates(financial, global_table, factors)
        create_figures(financial, global_table, factors, stage / "figures")
        require(
            frozen_snapshot() == audit["official_sha256_worktree"], "Artefacts modifiés"
        )
        require(verify_manifest() == audit["manifest_entries"], "Manifeste modifié")
        audit["max_accounting_error_usdt"] = float(
            financial.max_accounting_error_usdt.max()
        )
        (stage / "audit.json").write_text(
            json.dumps(audit, indent=2) + "\n", encoding="utf-8"
        )
    print(f"Diagnostics publiés dans {args.output}", flush=True)


if __name__ == "__main__":
    main()

"""Rejouer les décisions E15 ou E16 sur V1 à V4 après autorisation de la campagne."""

import argparse
import itertools
import json
from pathlib import Path
from time import perf_counter

import numpy as np
import pandas as pd
import torch

from src.analyze_costs import reconcile
from src.analyze_feature_engineering_diagnostics import load_agent
from src.analyze_final import risk_metrics
from src.rl_trading.diagnostics import _replay_episode
from src.rl_trading.io import atomic_output_dir, require, sha256_file, write_json
from src.run_combined_experiment import CUTOFF, OUTPUT, ROOT
from src.trading_env import make_env
from studies.combined_audit import SEEDS, WINDOWS, frozen_snapshot, verify_manifest
from studies.combined_stats import METRICS
from studies.frozen_policies import ENSEMBLES, FILTERS, THRESHOLD, FrozenPolicy

SINGLES = ("00000", "01000", "10111", "11010")
TRIOS = (("00000", "10000", "00001"), ("01000", "11010", "11000"))
FINANCE = OUTPUT / "diagnostics" / "financial_runs.csv"


def design(phase):
    require(phase in ("E15", "E16"), "Phase inconnue")
    groups = [(code,) for code in SINGLES] if phase == "E15" else TRIOS
    methods = FILTERS if phase == "E15" else ENSEMBLES
    return list(itertools.product(groups, methods, WINDOWS, SEEDS))


def protocol(phase):
    files = [
        Path(__file__),
        Path(__file__).with_name("frozen_policies.py"),
        OUTPUT / "batch_manifest.json",
        OUTPUT / "progress.csv",
        FINANCE,
    ]
    return {
        "phase": phase,
        "windows": list(WINDOWS),
        "seeds": list(SEEDS),
        "threshold": THRESHOLD,
        "consecutive": 2,
        "primary": ["00000", "combine"] if phase == "E15" else ["01000", "moyenne_q"],
        "episodes": len(design(phase)),
        "sources": {p.relative_to(ROOT).as_posix(): sha256_file(p) for p in files},
    }


def episode(rows, method, window, seed, run_id):
    require(window in WINDOWS and seed in SEEDS, "Bloc hors développement")
    require(
        rows.positions.nunique() == rows.feature_set.nunique() == 1,
        "Observations ou actions incompatibles",
    )
    positions = [float(p) for p in rows.positions.iloc[0].split(",")]
    env = make_env(
        "validation",
        window=window,
        feature_set=rows.feature_set.iloc[0],
        positions=positions,
    )
    try:
        networks = []
        for member in rows.itertuples():
            path = ROOT / "models" / member.model_run / "dqn.pt"
            require(
                sha256_file(path) == member.sha256, f"Poids modifiés {member.model_run}"
            )
            agent = load_agent(
                member.model_run, seed, positions, env.observation_space.shape[0]
            )
            networks.append(agent.q_network)
        replay = _replay_episode(
            FrozenPolicy(networks, positions, method),
            env,
            seed=seed,
            positions=positions,
            metadata={},
            run_id=run_id,
        )
    finally:
        env.close()
    trace = replay["frame"]
    dates = pd.to_datetime(trace.date_utc, utc=True)
    require(dates.max() < CUTOFF, "Épisode hors période de développement")
    require(
        replay["terminated"] or len(trace) == rows.validation_observations.iloc[0] - 1,
        "Trajectoire incomplète",
    )
    fees = float(trace.commission.sum())
    pnl = replay["values"][-1] - replay["initial_value"]
    reconcile(pnl, trace.holding_pnl.sum() - fees + trace.interest_effect.sum())
    risk = risk_metrics(replay["values"])
    return {
        "return_pct": 100 * risk["total_return"],
        "drawdown_pct": 100 * risk["max_drawdown"],
        "fees_usdt": fees,
        "turnover": float(trace.turnover.sum()),
        "net_exposure": float(trace.target_position.mean()),
        "abs_exposure": float(trace.target_position.abs().mean()),
        "changes": int(replay["action_changes"]),
        "steps": len(trace),
        "terminated": bool(replay["terminated"]),
    }


def comparisons(results, baseline, primary):
    details = []
    for (members, method), group in results.groupby(["members", "method"]):
        codes = members.split("+")
        for code in codes:
            ref = baseline.loc[baseline.experiment.eq(f"E14_{code}")]
            merged = group.merge(
                ref[["window", "seed", *METRICS]],
                on=["window", "seed"],
                suffixes=("", "_ref"),
                validate="one_to_one",
            )
            blocks = set(zip(merged.window, merged.seed, strict=True))
            require(
                blocks == set(itertools.product(WINDOWS, SEEDS)), "Paires incomplètes"
            )
            for key in METRICS:
                delta = merged[key] - merged[f"{key}_ref"]
                merged[f"delta_{key}"] = delta.mask(delta.abs() <= 1e-9, 0)
            require(
                np.isfinite(merged[[f"delta_{m}" for m in METRICS]]).all().all(),
                "Mesure appariée non finie",
            )
            merged["reference"] = code
            merged["selection_reference"] = code == codes[0]
            merged["primary"] = code == codes[0] and [code, method] == primary
            details.append(merged)
    paired = pd.concat(details, ignore_index=True)
    keys = ["members", "method", "reference", "selection_reference", "primary"]
    window = paired.groupby([*keys, "window"]).delta_return_pct.mean()
    summary = paired.groupby(keys).agg(
        return_pct=("return_pct", "mean"),
        median_pct=("return_pct", "median"),
        std_pp=("return_pct", "std"),
        gain_pp=("delta_return_pct", "mean"),
        median_gain_pp=("delta_return_pct", "median"),
        dd_pp=("delta_drawdown_pct", "mean"),
        fees_delta=("delta_fees_usdt", "mean"),
        turnover_delta=("delta_turnover", "mean"),
        abs_exposure=("abs_exposure", "mean"),
        failures=("terminated", "sum"),
    )
    summary["positive_windows"] = window.gt(0).groupby(keys).sum()
    summary["worst_window_gain_pp"] = window.groupby(keys).min()
    summary = summary.reset_index()
    summary["eligible"] = (
        summary.selection_reference
        & (summary.gain_pp > 0)
        & (summary.positive_windows >= 3)
        & (summary.dd_pp <= 0)
        & (summary.fees_delta < 0)
        & (summary.turnover_delta < 0)
    )
    return paired, summary.sort_values(
        ["eligible", "worst_window_gain_pp", "median_gain_pp", "members", "method"],
        ascending=[False, False, False, True, True],
    )


def run_phase(phase):
    before = frozen_snapshot()
    verify_manifest()
    spec = protocol(phase)
    dest = ROOT / "results" / f"{phase.lower()}_frozen"
    if not dest.exists():
        with atomic_output_dir(dest) as stage:
            write_json(stage / "protocol.json", spec)
            (stage / "episodes").mkdir()
    require(
        json.loads((dest / "protocol.json").read_bytes()) == spec, "Protocole modifié"
    )
    source = pd.read_csv(OUTPUT / "progress.csv").set_index(
        ["experiment", "window", "seed"]
    )
    baseline = pd.read_csv(FINANCE)
    torch.set_num_threads(1)
    records = []
    for codes, method, window, seed in design(phase):
        members = "+".join(codes)
        run_id = f"{members}_{method}_{window}_{seed}"
        path = dest / "episodes" / f"{run_id}.json"
        identity = {
            "members": members,
            "method": method,
            "window": window,
            "seed": seed,
        }
        if path.exists():
            record = json.loads(path.read_bytes())
            require(
                all(record[k] == v for k, v in identity.items()), "Reprise incohérente"
            )
        else:
            rows = source.loc[[(f"E14_{code}", window, seed) for code in codes]]
            started = perf_counter()
            measured = episode(rows, method, window, seed, run_id)
            record = {**identity, **measured, "seconds": perf_counter() - started}
            write_json(path, record)
        records.append(record)
        if len(records) % 12 == 0:
            print(f"{phase} {len(records)}/{spec['episodes']}", flush=True)
    require(frozen_snapshot() == before, "Gel officiel modifié")
    results = pd.DataFrame(records)
    paired, summary = comparisons(results, baseline, spec["primary"])
    target = dest / "analysis"
    if not target.exists():
        with atomic_output_dir(target) as stage:
            results.to_csv(stage / "episodes.csv", index=False)
            paired.to_csv(stage / "paired.csv", index=False)
            summary.to_csv(stage / "summary.csv", index=False)
    print(summary.loc[summary.primary].to_string(index=False), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("phase", choices=("E15", "E16"))
    parser.add_argument(
        "--run", action="store_true", help="Exécuter la campagne choisie"
    )
    args = parser.parse_args()
    if args.run:
        run_phase(args.phase)
    else:
        print(json.dumps(protocol(args.phase), indent=2))


if __name__ == "__main__":
    main()

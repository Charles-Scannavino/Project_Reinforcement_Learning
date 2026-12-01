"""Préparer ou exécuter les douze comparaisons E17 appariées à E10d."""

import argparse
import itertools
from pathlib import Path
from time import perf_counter

import pandas as pd
import torch
from filelock import FileLock

from src import train
from src.rl_trading.io import (
    atomic_output_dir,
    read_json,
    require,
    sha256_file,
    write_json,
)
from src.run_combined_batch import atomic_csv
from src.run_combined_experiment import OUTPUT, ROOT, build_args, load_frames
from src.trading_env import _make_env
from studies.close_post_e16 import financial_trace
from studies.combined_audit import SEEDS, WINDOWS, frozen_snapshot, verify_manifest
from studies.dueling_e17 import DuelingDDQNAgent

DEST = ROOT / "results/e17_dueling"
METRICS = ("return_pct", "drawdown_pct", "fees_usdt", "turnover")
CONTROL_SHA = "2c72cf46025b142f1114f24c5b55c5f4edd61cc79e72f9d2c938383bc0391838"


def paired_plan():
    verify_manifest()
    controls_path = OUTPUT / "diagnostics/financial_runs.csv"
    require(sha256_file(controls_path) == CONTROL_SHA, "Diagnostics E14 modifiés")
    all_rows = pd.read_csv(OUTPUT / "experiment_plan.csv", keep_default_na=False)
    history = pd.read_csv(OUTPUT / "historical_audit.csv")
    finance = pd.read_csv(controls_path)
    selected = all_rows[all_rows.experiment == "E14_01000"]
    keys = set(zip(selected.window, selected.seed, strict=True))
    require(
        len(selected) == 12 and keys == set(itertools.product(WINDOWS, SEEDS)),
        "Grille E10d incorrecte",
    )
    finance = finance.set_index("run_id", verify_integrity=True)
    history = history.set_index("run_id", verify_integrity=True)
    pairs = []
    for row in selected.to_dict("records"):
        rid = row["run_id"]
        ref, aud = finance.loc[rid], history.loc[rid]
        require(
            aud.compatible
            and ref.model_run == aud.historical_run
            and aud.historical_experiment == row["historical_candidate"] == "E10d"
            and (ref.window, ref.seed)
            == (aud.window, aud.seed)
            == (row["window"], row["seed"])
            and sha256_file(ROOT / "models" / ref.model_run / "dqn.pt") == aud.sha256,
            f"Témoin incompatible {rid}",
        )
        row.update(experiment="E17_01000", run_id=rid.replace("E14_", "E17_", 1))
        pairs.append((row, ref, aud.sha256))
    return pairs


def train_cell(row, out):
    args, positions = build_args(row)
    plan = train.validate_args(args, final_training=False)
    training, validation, start, end = load_frames(row)
    train._seed_everything(args.seed, "cpu", deterministic_cuda=False)
    env = _make_env(training, positions=positions)
    try:
        agent = DuelingDDQNAgent(
            state_size=env.observation_space.shape[0],
            n_actions=env.action_space.n,
            seed=args.seed,
            device="cpu",
            **plan.agent_config,
            **plan.agent_v2_kwargs,
        )
        config = train.build_config(args, plan, final_training=False)
        config.update(
            architecture="dueling",
            train_start=start.isoformat(),
            train_end_exclusive=end.isoformat(),
            run_id=row["run_id"],
            parameters=sum(p.numel() for p in agent.q_network.parameters()),
        )
        write_json(out / "config.json", config)
        train.train_loop(
            args, env, agent, plan, output=out, model_dir=out, final_training=False
        )
    finally:
        env.close()
    require(agent.updates == plan.updates_budget == 19751, "Budget incorrect")
    torch.save(agent.q_network.state_dict(), out / "dqn.pt")
    env = _make_env(validation, positions=positions)
    try:
        result = financial_trace(agent, env, args.seed, positions)
    finally:
        env.close()
    require(
        result["terminated"] or result["steps"] == len(validation) - 1,
        "Trajectoire incomplète",
    )
    return result


def cell(row, control, digest, binding):
    folder = DEST / row["run_id"]
    identity = {
        "row": row,
        "control": control.model_run,
        "control_sha256": digest,
        "sources": binding,
    }
    if not folder.exists():
        with atomic_output_dir(folder) as out:
            start = perf_counter()
            result = train_cell(row, out)
            write_json(
                out / "finance.json", {**result, "seconds": perf_counter() - start}
            )
            hashes = {p.name: sha256_file(p) for p in out.iterdir()}
            write_json(out / "manifest.json", {"identity": identity, "files": hashes})
    saved = read_json(folder / "manifest.json")
    require(
        saved["identity"] == identity
        and set(saved["files"])
        == {"config.json", "training.csv", "dqn.pt", "finance.json"},
        "Reprise E17",
    )
    for name, value in saved["files"].items():
        require(sha256_file(folder / name) == value, f"Sortie modifiée {folder / name}")
    result = read_json(folder / "finance.json")
    deltas = {f"delta_{k}": result[k] - float(control[k]) for k in METRICS}
    return {
        "run_id": row["run_id"],
        "window": row["window"],
        "seed": row["seed"],
        "control": control.model_run,
        **result,
        **{f"control_{k}": float(control[k]) for k in METRICS},
        **deltas,
    }


def summarize(pairs):
    deltas = [f"delta_{k}" for k in METRICS]
    returns = ["return_pct", "control_return_pct", *deltas]
    atomic_csv(pairs, DEST / "paires.csv")
    atomic_csv(
        pairs[returns]
        .agg(["mean", "median", "std", "min", "max"])
        .rename_axis("statistique")
        .reset_index(),
        DEST / "synthese.csv",
    )
    for key in ("seed", "window"):
        atomic_csv(
            pairs.groupby(key)[returns].mean().reset_index(), DEST / f"par_{key}.csv"
        )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", action="store_true", help="Lancer la campagne E17")
    args = parser.parse_args()
    require(__debug__, "Assertions requises")
    frozen = frozen_snapshot()
    cells = paired_plan()
    if not args.run:
        print("12 témoins validés, 12 cellules Dueling prévues, 960 000 interactions.")
        return
    torch.set_num_threads(1)
    DEST.mkdir(exist_ok=True)
    sources = [
        Path(__file__),
        ROOT / "studies/dueling_e17.py",
        ROOT / "studies/close_post_e16.py",
        ROOT / "studies/execute_post_e16.py",
        OUTPUT / "batch_manifest.json",
        ROOT / "docs/protocole-e17.md",
    ]
    binding = {p.relative_to(ROOT).as_posix(): sha256_file(p) for p in sources}
    with FileLock(str(DEST / "campagne.lock"), timeout=0):
        try:
            pairs = []
            for row, control, digest in cells:
                pairs.append(cell(row, control, digest, binding))
                print(f"E17 {len(pairs)}/12 | {row['run_id']}", flush=True)
            summarize(pd.DataFrame(pairs))
        finally:
            require(frozen_snapshot() == frozen, "Gel modifié")


if __name__ == "__main__":
    main()

"""Vérifier ou exécuter séquentiellement le protocole E14bis post-E16."""

import argparse
import hashlib
import json
import time
from pathlib import Path

import numpy as np
import pandas as pd
import torch
from filelock import FileLock
from gym_trading_env.utils.portfolio import TargetPortfolio

from src.analyze_costs import account_step, reconcile
from src.analyze_feature_engineering_diagnostics import load_agent
from src.rl_trading.io import require, sha256_file, write_json
from src.run_combined_batch import atomic_csv, verify_completed
from src.run_combined_experiment import CUTOFF, ROOT, load_frames, run
from src.trading_env import BORROW_INTEREST_RATE, TRADING_FEES, make_env
from studies.combined_audit import WINDOWS, frozen_snapshot, verify_manifest
from studies.confirm_combined import NEW_SEEDS as GROUPS
from studies.frozen_policies import FrozenPolicy
from studies.prepare_post_e16 import DEST, plans
from studies.stats_post_e16 import FINANCIAL, analyze

PROTOCOL_SHA = "6f1669b1295820775079f457cd0ad88e494622286d1cfcd83c64ee77634007ac"


def verify_protocol():
    require(__debug__, "Les assertions du moteur historique doivent être actives")
    path = DEST / "protocole.json"
    require(sha256_file(path) == PROTOCOL_SHA, "Protocole modifié")
    protocol = json.loads(path.read_bytes())
    for directory, hashes in (
        (ROOT, protocol["sources_sha256"]),
        (DEST, protocol["plans_sha256"]),
    ):
        for name, digest in hashes.items():
            require(
                sha256_file(directory / name) == digest, f"Empreinte invalide {name}"
            )
    train = pd.read_csv(DEST / "entrainements.csv", keep_default_na=False)
    policies = pd.read_csv(DEST / "politiques.csv", dtype={"code": str})
    raw = pd.read_csv(
        ROOT / "results/combined_optimization/experiment_plan.csv",
        keep_default_na=False,
    )
    expected_train, expected_eval = plans(raw)
    pd.testing.assert_frame_equal(train, expected_train)
    pd.testing.assert_frame_equal(policies, expected_eval)
    verify_manifest()
    for row in train.drop_duplicates(["experiment", "window"]).to_dict("records"):
        history, validation, _, end = load_frames(row)
        require(
            history.index.max() < end == validation.index.min()
            and validation.index.max() < CUTOFF,
            "Chevauchement chronologique",
        )
    return train, policies


def manifest():
    files = [Path(__file__), Path(__file__).with_name("stats_post_e16.py")]
    return {
        "protocol_sha256": PROTOCOL_SHA,
        "sources": {f.name: sha256_file(f) for f in files},
    }


@torch.inference_mode()
def replay_financial(policy, env, seed, positions):
    state, info = env.reset(seed=seed)
    env.action_space.seed(seed)
    initial = float(info["portfolio_valuation"])
    reconcile(initial, 1000)
    reconcile(info["position"], 0)
    portfolio = TargetPortfolio(position=0.0, value=initial, price=info["data_close"])
    values, records = [initial], []
    terminated = truncated = False
    while not (terminated or truncated):
        action = int(policy.choose_action_eval(state))
        require(env.action_space.contains(action), "Action hors espace")
        previous = info
        state, _, terminated, truncated, info = env.step(action)
        date = pd.to_datetime(info["date"], utc=True)
        require(
            date - pd.to_datetime(previous["date"], utc=True) == pd.Timedelta(hours=1)
            and date < CUTOFF,
            "Chronologie horaire incorrecte",
        )
        cost = account_step(
            portfolio=portfolio,
            old_position=previous["position"],
            new_position=positions[action],
            price_before=previous["data_close"],
            price_after=info["data_close"],
            trading_fees=TRADING_FEES,
            borrow_interest_rate=BORROW_INTEREST_RATE,
        )
        reconcile(cost["value_after"], info["portfolio_valuation"])
        reconcile(positions[action], info["position"])
        values.append(float(info["portfolio_valuation"]))
        records.append({**cost, "target_position": positions[action], "date_utc": date})
    return {
        "frame": pd.DataFrame(records),
        "values": values,
        "terminated": terminated,
        "initial_value": initial,
    }


def evaluate(row, model_row, member_path):
    require(row.seed in GROUPS and row.window in WINDOWS, "Cellule hors plan")
    positions = [float(p) for p in model_row.positions.split(",")]
    env = make_env(
        "validation",
        window=row.window,
        feature_set=model_row.feature_set,
        positions=positions,
    )
    try:
        agent = load_agent(
            row.model_run,
            int(row.seed),
            positions,
            env.observation_space.shape[0],
        )
        policy = (
            agent
            if row.method == "glouton"
            else FrozenPolicy([agent.q_network], positions, row.method)
        )
        replay = replay_financial(
            policy,
            env,
            seed=int(row.seed),
            positions=positions,
        )
    finally:
        env.close()
    trace = replay["frame"]
    require(
        replay["terminated"]
        or len(trace) == int(model_row.validation_observations) - 1,
        f"Trajectoire incomplète {row.evaluation_id}",
    )
    require(
        pd.to_datetime(trace.date_utc, utc=True).max() < CUTOFF, "Date hors protocole"
    )
    fees = float(trace.commission.sum())
    pnl = replay["values"][-1] - replay["initial_value"]
    reconcile(pnl, trace.holding_pnl.sum() - fees + trace.interest_effect.sum())
    values = np.asarray(replay["values"])
    risk = {
        "total_return": float(values[-1] / values[0] - 1),
        "max_drawdown": 1.0
        if replay["terminated"]
        else float(np.max(1 - values / np.maximum.accumulate(values))),
    }
    if row.method == "glouton":
        reconcile(risk["total_return"], model_row.exact_portfolio_return)
        reconcile(risk["max_drawdown"], model_row.max_drawdown)
    return {
        "evaluation_id": row.evaluation_id,
        "model_run": row.model_run,
        "code": row.code,
        "method": row.method,
        "window": row.window,
        "seed": int(row.seed),
        "weight_sha256": sha256_file(member_path),
        "return_pct": 100 * risk["total_return"],
        "fees_usdt": fees,
        "turnover": float(trace.turnover.sum()),
        "drawdown_pct": 100 * risk["max_drawdown"],
        "net_exposure": float(trace.target_position.mean()),
        "abs_exposure": float(trace.target_position.abs().mean()),
        "steps": len(trace),
        "terminated": bool(replay["terminated"]),
    }


def checkpoint_training(train, dest):
    path = dest / "entrainements.csv"
    saved = {}
    if path.exists():
        frame = pd.read_csv(path)
        require(
            frame.run_id.is_unique and set(frame.run_id) <= set(train.run_id),
            "Reprise hors plan",
        )
        saved = dict(zip(frame.run_id, frame.sha256, strict=True))
    records = []
    for row in train.to_dict("records"):
        rid = row["run_id"]
        rec = verify_completed(row)
        if rid in saved:
            require(
                rec is not None and rec["sha256"] == saved[rid],
                f"Poids manquants ou modifiés {rid}",
            )
        if rec is None:
            run(row)
            rec = verify_completed(row)
        require(rec is not None, f"Entraînement incomplet {rid}")
        records.append(rec)
        if rid not in saved:
            # Préserver aussi les lignes déjà validées plus loin dans le plan.
            saved[rid] = rec["sha256"]
            atomic_csv(pd.DataFrame(saved.items(), columns=["run_id", "sha256"]), path)
        print(f"Poids {len(records)}/{len(train)}", flush=True)
    atomic_csv(pd.DataFrame(records), path)
    return pd.DataFrame(records).set_index("run_id")


def checksum(record):
    return hashlib.sha256(
        json.dumps(record, sort_keys=True, allow_nan=False).encode()
    ).hexdigest()


def checkpoint_evaluations(policies, models, dest):
    folder = dest / "episodes"
    folder.mkdir(exist_ok=True)
    require(
        {p.stem for p in folder.glob("*.json")} <= set(policies.evaluation_id),
        "Épisode hors plan",
    )
    records = []
    for row in policies.itertuples(index=False):
        model = models.loc[row.model_run]
        path = folder / f"{row.evaluation_id}.json"
        if path.exists():
            entry = json.loads(path.read_bytes())
            result = entry["result"]
            require(checksum(result) == entry["sha256"], "Épisode modifié")
        else:
            start = time.perf_counter()
            result = evaluate(row, model, ROOT / "models" / row.model_run / "dqn.pt")
            result["seconds"] = time.perf_counter() - start
        require(
            all(result[key] == value for key, value in row._asdict().items())
            and result["weight_sha256"] == model.sha256,
            "Identité de l'épisode incorrecte",
        )
        require(all(np.isfinite(result[key]) for key in FINANCIAL), "Mesure non finie")
        if not path.exists():
            write_json(path, {"result": result, "sha256": checksum(result)})
        records.append(result)
        print(f"Évaluation {len(records)}/{len(policies)}", flush=True)
    return pd.DataFrame(records)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", action="store_true")
    args = parser.parse_args()
    train, policies = verify_protocol()
    before = frozen_snapshot()
    expected = manifest()
    path = DEST / "execution_manifest.json"
    require(
        json.loads(path.read_bytes()) == expected, "Manifeste d'exécution incompatible"
    )
    if not args.run:
        print("84 entraînements, 168 évaluations, 12 découpages temporels vérifiés.")
        return
    torch.set_num_threads(1)
    dest = DEST / "execution"
    dest.mkdir(exist_ok=True)
    with FileLock(str(dest / "campagne.lock"), timeout=0):
        binding = dest / "execution_manifest.json"
        if binding.exists():
            require(
                json.loads(binding.read_bytes()) == expected,
                "Version de reprise incompatible",
            )
        else:
            require(
                not any(p.name != "campagne.lock" for p in dest.iterdir()),
                "Reprise sans manifeste",
            )
            write_json(binding, expected)
        try:
            models = checkpoint_training(train, dest)
            finance = checkpoint_evaluations(policies, models, dest)
            atomic_csv(finance, dest / "finances.csv")
            analyze(finance, dest)
        finally:
            require(frozen_snapshot() == before, "Gel modifié")


if __name__ == "__main__":
    main()

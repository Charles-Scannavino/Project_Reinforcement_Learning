"""Run and resume the E14 factorial design without touching official artifacts."""

import argparse
import json
from contextlib import redirect_stdout
from datetime import UTC, datetime, timedelta
from itertools import combinations
from time import perf_counter, sleep

import numpy as np
import pandas as pd
import torch

from src import train
from src.agents.dqn import DoubleDQNAgent
from src.run_combined_experiment import (
    OUTPUT,
    ROOT,
    build_args,
    compare_weights,
    digest,
    load_frames,
    protected_hashes,
    run,
)
from src.trading_env import DATA, _make_env
from src.validation import evaluate_validation

FACTORS = [f"factor_{letter}" for letter in "ABCDE"]


def atomic_csv(frame, path):
    """Publish a complete CSV, allowing Windows readers time to release the file."""
    temporary = path.with_suffix(".tmp")
    frame.to_csv(temporary, index=False)
    delays = (0.1, 0.2, 0.4, 0.8, 1.6, 3.2, 6.4)
    for delay in delays:
        try:
            temporary.replace(path)
            return
        except PermissionError as error:
            if getattr(error, "winerror", None) not in (5, 32, 33):
                raise
            sleep(delay)
    # Propagate the original OS error on the last attempt and retain the complete tmp.
    temporary.replace(path)


def verify_completed(row):
    run_id = row["run_id"]
    folder = ROOT / "results" / run_id
    model = ROOT / "models" / run_id / "dqn.pt"
    if not folder.exists() and not model.parent.exists():
        return None
    required = (
        folder / "config.json",
        folder / "training.csv",
        folder / "validation.csv",
        model,
    )
    if not all(path.is_file() for path in required):
        raise RuntimeError(
            f"Incomplete run: {run_id}. Preserve its folders before retrying."
        )
    frame = pd.read_csv(folder / "validation.csv", keep_default_na=False)
    assert len(frame) == 1, run_id
    record = frame.iloc[0].to_dict()
    for key, value in row.items():
        record_key = "training_steps" if key == "steps" else key
        assert record[record_key] == value, (
            run_id,
            record_key,
            record[record_key],
            value,
        )
    assert record["source"] == "new", run_id
    assert int(record["training_steps"]) == 80000, run_id
    assert int(record["updates"]) == 19751, run_id
    assert digest(model) == record["sha256"], run_id
    config = json.loads((folder / "config.json").read_text(encoding="utf-8-sig"))
    assert config["factor_code"] == row["experiment"].split("_")[1], run_id
    for key in (
        "algorithm",
        "gamma",
        "feature_set",
        "target_update_freq",
        "seed",
        "steps",
    ):
        assert config[key] == row[key], (run_id, key)
    assert np.isfinite(float(record["exact_portfolio_return"])), run_id
    expected_steps = int(config["validation_observations"]) - 1
    assert int(record["validation_observations"]) == expected_steps + 1, run_id
    validation_steps = int(record["steps"])
    assert 0 < validation_steps <= expected_steps, run_id
    if not record["terminated"]:
        assert validation_steps == expected_steps, run_id
    # Restore numeric NaNs for undefined financial ratios, without changing plan fields.
    for key in (
        "annualized_sharpe",
        "annualized_sortino",
        "max_drawdown",
        "calmar_ratio",
    ):
        if record.get(key) == "":
            record[key] = np.nan
    return {**row, **record, "model_run": run_id}


def reevaluate(row, historical):
    run_id = historical["historical_run"]
    model = ROOT / "models" / run_id / "dqn.pt"
    assert digest(model) == historical["sha256"], run_id
    args, positions = build_args(row)
    plan = train.validate_args(args, final_training=False)
    training, validation, start, end = load_frames(row)
    train._seed_everything(int(row["seed"]), "cpu", deterministic_cuda=False)
    env = _make_env(training, positions=positions)
    try:
        agent = DoubleDQNAgent(
            state_size=env.observation_space.shape[0],
            n_actions=env.action_space.n,
            seed=int(row["seed"]),
            device="cpu",
            **plan.agent_config,
            **plan.agent_v2_kwargs,
        )
    finally:
        env.close()
    agent.q_network.load_state_dict(
        torch.load(model, map_location="cpu", weights_only=True)
    )
    metrics = evaluate_validation(
        agent,
        seed=int(row["seed"]),
        window=row["window"],
        feature_set=row["feature_set"],
        positions=positions,
    )
    assert (
        abs(100 * metrics["exact_portfolio_return"] - historical["return_pct"]) < 0.0002
    ), run_id
    assert not metrics["terminated"], run_id
    assert metrics["steps"] == len(validation) - 1, run_id
    return {
        **row,
        "source": "historical",
        "model_run": run_id,
        "train_start": start.isoformat(),
        "train_end_exclusive": end.isoformat(),
        "train_observations": len(training),
        "validation_observations": len(validation),
        "training_steps": 80000,
        "updates": plan.updates_budget,
        "sha256": digest(model),
        "elapsed_seconds": 0.0,
        **metrics,
    }


def manifest():
    files = [
        OUTPUT / name
        for name in (
            "experiment_plan.csv",
            "historical_audit.csv",
            "reproduction_controls.csv",
        )
    ]
    files.extend(
        DATA / name
        for name in (
            "train.pkl",
            "train_inner.pkl",
            "validation.pkl",
            "train_e12_volatility.pkl",
        )
    )
    files.extend(sorted((ROOT / "src").rglob("*.py")))
    hashes = {path.relative_to(ROOT).as_posix(): digest(path) for path in files}
    target = OUTPUT / "batch_manifest.json"
    if target.exists():
        assert json.loads(target.read_text(encoding="utf-8")) == hashes, (
            "Batch inputs changed"
        )
    else:
        target.write_text(
            json.dumps(hashes, indent=2, sort_keys=True) + "\n", encoding="utf-8"
        )


def summarize(rows):
    frame = pd.DataFrame(rows)
    assert len(frame) == 384
    assert frame["run_id"].is_unique
    assert (frame.groupby("experiment").size() == 12).all()
    assert (frame["source"] == "new").sum() == 312
    baseline = frame.loc[
        frame["experiment"] == "E14_00000", ["window", "seed", "exact_portfolio_return"]
    ]
    baseline = baseline.rename(columns={"exact_portfolio_return": "baseline_return"})
    frame = frame.merge(baseline, on=["window", "seed"], validate="many_to_one")
    frame["gain_pp"] = 100 * (
        frame["exact_portfolio_return"] - frame["baseline_return"]
    )
    frame["return_pct"] = 100 * frame["exact_portfolio_return"]
    frame["win_vs_baseline"] = frame["gain_pp"] > 1e-10
    frame["beat_market"] = frame["exact_portfolio_return"] > frame["market_return"]
    atomic_csv(frame, OUTPUT / "run_summary.csv")
    ranking = (
        frame.groupby("experiment", as_index=False)
        .agg(
            mean_return_pct=("return_pct", "mean"),
            median_return_pct=("return_pct", "median"),
            std_return_pct=("return_pct", "std"),
            worst_return_pct=("return_pct", "min"),
            mean_gain_pp=("gain_pp", "mean"),
            wins_vs_baseline=("win_vs_baseline", "sum"),
            wins_vs_market=("beat_market", "sum"),
            mean_drawdown=("max_drawdown", "mean"),
            mean_turnover=("notional_turnover", "mean"),
        )
        .sort_values("mean_return_pct", ascending=False)
    )
    atomic_csv(ranking, OUTPUT / "summary_global.csv")
    by_window = frame.groupby(["experiment", "window"], as_index=False).agg(
        mean_return_pct=("return_pct", "mean"),
        mean_gain_pp=("gain_pp", "mean"),
        mean_drawdown=("max_drawdown", "mean"),
    )
    atomic_csv(by_window, OUTPUT / "summary_by_window.csv")
    effects = []
    for a in FACTORS:
        effect = (
            frame.loc[frame[a] == 1, "return_pct"].mean()
            - frame.loc[frame[a] == 0, "return_pct"].mean()
        )
        effects.append({"term": a, "order": 1, "contrast_pp": effect})
    for a, b in combinations(FACTORS, 2):
        means = frame.groupby([a, b])["return_pct"].mean()
        contrast = (
            means.loc[(1, 1)]
            - means.loc[(1, 0)]
            - means.loc[(0, 1)]
            + means.loc[(0, 0)]
        )
        effects.append({"term": f"{a}:{b}", "order": 2, "contrast_pp": contrast})
    atomic_csv(pd.DataFrame(effects), OUTPUT / "factor_effects.csv")
    print("\n===== E14 RANKING (EXPLORATORY) =====")
    print(ranking.to_string(index=False), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--all", action="store_true", required=True)
    parser.parse_args()
    torch.set_num_threads(1)
    started = perf_counter()
    before = protected_hashes()
    print(
        f"START: {datetime.now(UTC).astimezone().isoformat(timespec='seconds')}",
        flush=True,
    )
    manifest()
    plan = pd.read_csv(OUTPUT / "experiment_plan.csv", keep_default_na=False)
    audit = pd.read_csv(OUTPUT / "historical_audit.csv").set_index("run_id")
    controls = pd.read_csv(OUTPUT / "reproduction_controls.csv")
    assert len(plan) == 384
    assert plan["run_id"].is_unique
    assert len(audit) == 72
    assert audit.index.is_unique
    assert audit["compatible"].all()
    assert len(controls) == 6
    assert controls["compatible"].all()
    assert controls["identical_weights"].all()
    historical = plan.loc[plan["historical_candidate"] != ""].to_dict("records")
    pending = plan.loc[plan["historical_candidate"] == ""].to_dict("records")
    assert len(historical) == 72
    assert len(pending) == 312
    # Re-check all six control weights against their audited historical reference.
    plan_index = plan.set_index("run_id", drop=False)
    for control in controls.to_dict("records"):
        row = plan_index.loc[control["run_id"]].to_dict()
        assert verify_completed(row) is not None
        old = ROOT / "models" / control["historical_run"] / "dqn.pt"
        new = ROOT / "models" / control["run_id"] / "dqn.pt"
        assert compare_weights(new, old), control["run_id"]
    # Run the most complex configuration first; it counts toward the 312.
    pending.sort(
        key=lambda row: (row["experiment"] != "E14_11111", row["window"], row["run_id"])
    )
    rows = []
    remaining = []
    log_dir = OUTPUT / "logs"
    log_dir.mkdir(exist_ok=True)
    try:
        rows.extend(reevaluate(row, audit.loc[row["run_id"]]) for row in historical)
        print("HISTORICAL REEVALUATIONS VERIFIED: 72/72", flush=True)
        for row in pending:
            record = verify_completed(row)
            if record is None:
                remaining.append(row)
            else:
                rows.append(record)
        initial = len(rows)
        atomic_csv(pd.DataFrame(rows), OUTPUT / "progress.csv")
        print(
            f"ALREADY COVERED: {initial}/384 | NEW RUNS LEFT: {len(remaining)}",
            flush=True,
        )
        for index, row in enumerate(remaining, 1):
            run_id = row["run_id"]
            log = log_dir / f"{run_id}.log"
            print(f"START RUN {index}/{len(remaining)}: {run_id}", flush=True)
            with log.open("a", encoding="utf-8") as handle, redirect_stdout(handle):
                run(row)
            record = verify_completed(row)
            assert record is not None, run_id
            rows.append(record)
            atomic_csv(pd.DataFrame(rows), OUTPUT / "progress.csv")
            elapsed = perf_counter() - started
            average = sum(float(r["elapsed_seconds"]) for r in rows[initial:]) / index
            eta = average * (len(remaining) - index)
            end = datetime.now(UTC).astimezone() + timedelta(seconds=eta)
            print(
                f"OK {run_id} | return={float(record['exact_portfolio_return']):.4%} "
                f"| progress={len(rows)}/384 ({len(rows) / 384:.2%}) "
                f"| elapsed={timedelta(seconds=int(elapsed))} "
                f"| ETA={timedelta(seconds=int(eta))} | finish={end:%Y-%m-%d %H:%M:%S}",
                flush=True,
            )
        summarize(rows)
    finally:
        assert protected_hashes() == before, "Official artifacts changed"
    print("\nFACTORIAL RESULTS: 384/384")
    print("HISTORICAL MODELS: 72 | NEW FACTORIAL MODELS: 312 | CONTROLS: 6")
    print("NEW FACTORIAL INTERACTIONS: 24960000")
    print(f"END: {datetime.now(UTC).astimezone().isoformat(timespec='seconds')}")
    print(f"ELAPSED THIS SESSION: {timedelta(seconds=int(perf_counter() - started))}")
    print("PROTECTED ARTIFACTS UNCHANGED")
    print("E14 BATCH COMPLETED")


if __name__ == "__main__":
    main()

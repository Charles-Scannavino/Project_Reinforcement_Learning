"""Verify E13 checkpoint and rolling-history reproducibility."""

import hashlib
from itertools import pairwise
from pathlib import Path

import numpy as np
import pandas as pd
import torch

from src.analyze_training_strategy import run_name

ROOT = Path(__file__).resolve().parents[1]
WINDOWS = ("V1", "V2", "V3", "V4")
SEEDS = (42, 43, 44)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify_models():
    verified = 0

    for window in WINDOWS:
        for seed in SEEDS:
            for experiment in ("E13i", "E13j"):
                run = f"{experiment}_{window}_seed{seed}"

                validation = pd.read_csv(ROOT / "results" / run / "validation.csv")

                policies = [("Last", "dqn.pt")]

                if experiment == "E13i":
                    policies.append(("Best", "best_dqn.pt"))

                for policy, filename in policies:
                    row = validation.loc[validation["policy"] == policy]

                    assert len(row) == 1

                    model = ROOT / "models" / run / filename

                    assert digest(model) == row["sha256"].iloc[0]

                    verified += 1

    assert verified == 36

    print("MODEL HASHES VERIFIED: 36/36")


def verify_checkpoint_reproducibility():
    verified = 0

    for previous, current in pairwise(WINDOWS):
        for seed in SEEDS:
            baseline = run_name(previous, "E5d", seed)
            candidate = f"E13i_{current}_seed{seed}"

            old = torch.load(
                ROOT / "models" / baseline / "dqn.pt",
                map_location="cpu",
                weights_only=True,
            )

            new = torch.load(
                ROOT / "models" / candidate / "dqn.pt",
                map_location="cpu",
                weights_only=True,
            )

            assert old.keys() == new.keys()

            assert all(torch.equal(old[key], new[key]) for key in old), (
                baseline,
                candidate,
            )

            verified += 1

            print(f"IDENTICAL: {baseline} / {candidate}")

    assert verified == 9

    print("CHECKPOINT REPRODUCIBILITY: 9/9")


def verify_paired_returns():
    paired = pd.read_csv(ROOT / "results/history_robustness/paired_vs_E5d.csv")

    assert len(paired) == 12
    assert not paired.duplicated(["window", "seed"]).any()

    verified = 0

    for window in WINDOWS:
        for seed in SEEDS:
            baseline = run_name(window, "E5d", seed)
            candidate = f"E13j_{window}_seed{seed}"

            old = pd.read_csv(ROOT / "results" / baseline / "validation.csv")

            new = pd.read_csv(ROOT / "results" / candidate / "validation.csv")

            old = old.loc[(old["agent"] == "DDQN") & (old["seed"] == seed)]

            assert len(old) == 1
            assert len(new) == 1

            old = old.iloc[0]
            new = new.iloc[0]

            assert new["seed"] == seed
            assert new["window"] == window
            assert new["policy"] == "Last"
            assert int(old["steps"]) == int(new["steps"])

            np.testing.assert_allclose(
                old["market_return"],
                new["market_return"],
                atol=1e-8,
                rtol=0,
            )

            e5d = float(np.expm1(old["total_reward"]))
            e13j = float(new["exact_portfolio_return"])

            np.testing.assert_allclose(
                e5d,
                old["portfolio_return"],
                atol=0.000051,
                rtol=0,
            )

            row = paired.loc[(paired["window"] == window) & (paired["seed"] == seed)]

            assert len(row) == 1

            row = row.iloc[0]

            np.testing.assert_allclose(
                [
                    row["E5d_pct"],
                    row["E13j_pct"],
                    row["gain_pp"],
                ],
                [
                    100 * e5d,
                    100 * e13j,
                    100 * (e13j - e5d),
                ],
                atol=1e-8,
                rtol=0,
            )

            verified += 1

            print(f"PAIRED OK: {window} seed={seed} gain={100 * (e13j - e5d):+.6f} pp")

    assert verified == 12

    print("PAIRED COMPARISONS VERIFIED: 12/12")
    print(f"MEAN GAIN: {paired['gain_pp'].mean():+.6f} pp")


def main():
    torch.set_num_threads(1)

    verify_models()
    verify_checkpoint_reproducibility()
    verify_paired_returns()

    print("E13 REPRODUCIBILITY VERIFIED")


if __name__ == "__main__":
    main()

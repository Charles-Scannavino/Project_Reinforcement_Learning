"""Financial diagnostics for E13i Best and Last policies."""

import hashlib
from pathlib import Path
from unittest.mock import patch

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import torch

from src import analyze_training_strategy_diagnostics as diag

ROOT = Path(__file__).resolve().parents[1]
WINDOWS = ("V1", "V2", "V3", "V4")
SEEDS = (42, 43, 44)
POLICIES = ("Best", "Last")

OUTPUT = ROOT / "results" / "checkpoint_diagnostics"
FIGURES = ROOT / "figures" / "checkpoint_diagnostics"


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    if OUTPUT.exists() or FIGURES.exists():
        raise FileExistsError("Diagnostic outputs already exist")

    torch.set_num_threads(1)

    protected = [
        ROOT / "results/final/dqn.pt",
        ROOT / "results/final/config.json",
        ROOT / "results/final/training.csv",
        ROOT / "results/final/model_sha256.txt",
        ROOT / "results/final/evaluation_smoke.csv",
        ROOT / "eval/evaluation_results.csv",
    ]

    for window in WINDOWS:
        for seed in SEEDS:
            run = f"E13i_{window}_seed{seed}"

            protected.extend(
                [
                    ROOT / "models" / run / "dqn.pt",
                    ROOT / "models" / run / "best_dqn.pt",
                    ROOT / "results" / run / "validation.csv",
                    ROOT / "results" / run / "config.json",
                    ROOT / "results" / run / "training.csv",
                ]
            )

    hashes = {path: digest(path) for path in protected}

    traces = []
    summaries = []

    original_load_agent = diag.load_agent
    original_read_csv = pd.read_csv

    for window in WINDOWS:
        for seed in SEEDS:
            run = f"E13i_{window}_seed{seed}"
            validation_path = ROOT / "results" / run / "validation.csv"

            validation = original_read_csv(validation_path)

            for policy in POLICIES:
                expected = validation.loc[validation["policy"] == policy].iloc[0]

                filename = "best_dqn.pt" if policy == "Best" else "dqn.pt"

                model_path = ROOT / "models" / run / filename

                assert digest(model_path) == expected["sha256"]

                def load_agent(
                    run_id, seed_id, positions, state_dim, model_path=model_path
                ):
                    agent = original_load_agent(run_id, seed_id, positions, state_dim)

                    weights = torch.load(
                        model_path,
                        map_location="cpu",
                        weights_only=True,
                    )

                    agent.q_network.load_state_dict(weights, strict=True)

                    return agent

                def read_csv(
                    path,
                    *args,
                    validation_path=validation_path,
                    policy=policy,
                    **kwargs,
                ):
                    frame = original_read_csv(path, *args, **kwargs)

                    if Path(path) == validation_path:
                        frame = frame.loc[frame["policy"] == policy].copy()

                        frame["agent"] = "DDQN"

                    return frame

                checked = {
                    "parameters": 18181,
                    "updates": int(expected["checkpoint_updates"]),
                }

                with (
                    patch.object(diag, "load_run", return_value=checked),
                    patch.object(diag, "run_name", return_value=run),
                    patch.object(diag, "load_agent", side_effect=load_agent),
                    patch.object(diag.pd, "read_csv", side_effect=read_csv),
                ):
                    trace, summary = diag.diagnose(window, policy, seed)

                trace["policy"] = policy
                summary["policy"] = policy

                np.testing.assert_allclose(
                    summary["total_return"],
                    expected["exact_portfolio_return"],
                    rtol=1e-8,
                    atol=1e-10,
                )

                traces.append(trace)
                summaries.append(summary)

                print(
                    f"OK {run} {policy} "
                    f"| Return={summary['total_return']:.4%} "
                    f"| Fees={summary['commissions']:.4f} "
                    f"| {len(summaries)}/24",
                    flush=True,
                )

    history = pd.concat(traces, ignore_index=True)
    summary = pd.DataFrame(summaries)

    assert len(summary) == 24
    assert len(history) == 17544

    assert not summary.duplicated(["window", "seed", "policy"]).any()

    metrics = [
        "total_return",
        "max_drawdown",
        "hourly_volatility",
        "commissions",
        "cumulative_turnover",
        "holding_pnl",
        "net_interest_effect",
        "net_pnl",
        "action_change_rate_pct",
        "mean_target_position",
        "mean_abs_target_position",
    ]

    overall = summary.groupby("policy")[metrics].mean()

    by_window = summary.groupby(["window", "policy"])[metrics].mean()

    paired = summary.pivot(
        index=["window", "seed"],
        columns="policy",
        values="total_return",
    )

    paired["gain_pp"] = 100 * (paired["Best"] - paired["Last"])

    for path, expected_hash in hashes.items():
        assert digest(path) == expected_hash, path

    OUTPUT.mkdir(parents=True)
    FIGURES.mkdir(parents=True)

    history.to_csv(OUTPUT / "transaction_history.csv", index=False)

    summary.to_csv(OUTPUT / "run_summary.csv", index=False)

    overall.to_csv(OUTPUT / "summary_global.csv")
    by_window.to_csv(OUTPUT / "summary_by_window.csv")
    paired.to_csv(OUTPUT / "paired_gains.csv")

    for metric in metrics:
        ax = overall[metric].plot.bar(
            figsize=(9, 5),
            rot=0,
        )

        ax.set_title(f"E13i Best vs Last - {metric}")
        ax.axhline(0, color="black", linewidth=0.8)
        ax.figure.tight_layout()

        ax.figure.savefig(
            FIGURES / f"{metric}.png",
            dpi=180,
        )

        plt.close(ax.figure)

    ax = paired["gain_pp"].plot.bar(figsize=(12, 5))

    ax.set_title("Paired return difference: Best - Last")
    ax.set_ylabel("Percentage points")
    ax.axhline(0, color="black", linewidth=0.8)

    ax.figure.tight_layout()

    ax.figure.savefig(FIGURES / "paired_gains.png", dpi=180)

    plt.close(ax.figure)

    print("\n===== GLOBAL DIAGNOSTICS =====")
    print(overall.to_string())

    print("\n===== PAIRED GAINS =====")
    print(paired.to_string())

    print("\nPOLICIES:", len(summary))
    print("TRANSITIONS:", len(history))
    print("CSV FILES:", len(list(OUTPUT.glob("*.csv"))))
    print("FIGURES:", len(list(FIGURES.glob("*.png"))))

    print("PROTECTED ARTIFACTS UNCHANGED")
    print("E13i FINANCIAL DIAGNOSTICS OK")


if __name__ == "__main__":
    main()

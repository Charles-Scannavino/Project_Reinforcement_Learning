"""Financial diagnostics for E13j rolling training history."""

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

OUTPUT = ROOT / "results/history_diagnostics"
FIGURES = ROOT / "figures/history_diagnostics"


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def diagnose_run(window, seed):
    run = f"E13j_{window}_seed{seed}"

    validation_path = ROOT / "results" / run / "validation.csv"

    model_path = ROOT / "models" / run / "dqn.pt"

    original_read_csv = pd.read_csv

    validation = original_read_csv(validation_path)

    assert len(validation) == 1

    expected = validation.iloc[0]

    assert expected["policy"] == "Last"
    assert expected["seed"] == seed
    assert expected["window"] == window

    assert digest(model_path) == expected["sha256"]

    weights = torch.load(
        model_path,
        map_location="cpu",
        weights_only=True,
    )

    parameters = sum(tensor.numel() for tensor in weights.values())

    checked = {
        "parameters": parameters,
        "updates": int(expected["updates"]),
    }

    def read_csv(path, *args, **kwargs):
        frame = original_read_csv(path, *args, **kwargs)

        if Path(path).resolve() == validation_path.resolve():
            frame = frame.copy()
            frame["agent"] = "DDQN"

        return frame

    with (
        patch.object(
            diag,
            "load_run",
            return_value=checked,
        ),
        patch.object(
            diag,
            "run_name",
            return_value=run,
        ),
        patch.object(
            diag.pd,
            "read_csv",
            side_effect=read_csv,
        ),
    ):
        trace, summary = diag.diagnose(window, "E13j", seed)

    np.testing.assert_allclose(
        summary["total_return"],
        expected["exact_portfolio_return"],
        rtol=1e-8,
        atol=1e-10,
    )

    assert len(trace) == int(expected["steps"])

    trace["policy"] = "Last"
    summary["policy"] = "Last"

    return trace, summary


def main():
    if OUTPUT.exists() or FIGURES.exists():
        raise FileExistsError("History diagnostic outputs already exist")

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
            run = f"E13j_{window}_seed{seed}"

            protected.extend(
                [
                    ROOT / "models" / run / "dqn.pt",
                    ROOT / "results" / run / "config.json",
                    ROOT / "results" / run / "training.csv",
                    ROOT / "results" / run / "validation.csv",
                ]
            )

    hashes = {path: digest(path) for path in protected}

    traces = []
    summaries = []

    for window in WINDOWS:
        for seed in SEEDS:
            trace, summary = diagnose_run(window, seed)

            traces.append(trace)
            summaries.append(summary)

            print(
                f"OK E13j_{window}_seed{seed} "
                f"| return={summary['total_return']:.4%} "
                f"| fees={summary['commissions']:.4f} "
                f"| {len(summaries)}/12",
                flush=True,
            )

    history = pd.concat(traces, ignore_index=True)

    summary = pd.DataFrame(summaries)

    assert len(summary) == 12
    assert len(history) == 8772

    assert not summary.duplicated(["window", "seed"]).any()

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

    overall = summary[metrics].mean()

    by_window = summary.groupby("window")[metrics].mean()

    by_seed = summary.groupby("seed")[metrics].mean()

    for path, expected_hash in hashes.items():
        assert digest(path) == expected_hash, path

    OUTPUT.mkdir(parents=True)
    FIGURES.mkdir(parents=True)

    history.to_csv(
        OUTPUT / "transaction_history.csv",
        index=False,
    )

    summary.to_csv(
        OUTPUT / "run_summary.csv",
        index=False,
    )

    overall.to_frame("E13j").T.to_csv(OUTPUT / "summary_global.csv")

    by_window.to_csv(OUTPUT / "summary_by_window.csv")

    by_seed.to_csv(OUTPUT / "summary_by_seed.csv")

    for metric in metrics:
        ax = by_window[metric].plot.bar(
            figsize=(9, 5),
            rot=0,
        )

        ax.set_title(f"E13j by window - {metric}")
        ax.axhline(0, color="black", linewidth=0.8)

        ax.figure.tight_layout()

        ax.figure.savefig(
            FIGURES / f"{metric}.png",
            dpi=180,
        )

        plt.close(ax.figure)

    print("\n===== GLOBAL DIAGNOSTICS =====")
    print(overall.to_string())

    print("\n===== BY WINDOW =====")
    print(by_window.to_string())

    print("\n===== BY SEED =====")
    print(by_seed.to_string())

    print("\nMODELS VERIFIED: 12/12")
    print("POLICIES:", len(summary))
    print("TRANSITIONS:", len(history))
    print("CSV FILES:", len(list(OUTPUT.glob("*.csv"))))
    print("FIGURES:", len(list(FIGURES.glob("*.png"))))

    print("PROTECTED ARTIFACTS UNCHANGED")
    print("E13j FINANCIAL DIAGNOSTICS OK")


if __name__ == "__main__":
    main()

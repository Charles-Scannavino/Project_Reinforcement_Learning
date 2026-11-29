import json
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"
FIGURES = ROOT / "figures" / "per"

EXPERIMENTS = {
    "E5d": None,
    "E8u": 0.0,
    "E8a": 0.3,
    "E8b": 0.6,
    "E8c": 1.0,
}

SEEDS = (42, 43, 44)


def main():
    rows = []

    for experiment, alpha in EXPERIMENTS.items():
        for seed in SEEDS:
            if experiment == "E5d":
                run = f"E5d_exploration_seed{seed}"
            else:
                run = f"{experiment}_per_seed{seed}"

            folder = RESULTS / run

            config = json.loads((folder / "config.json").read_text())
            training = pd.read_csv(folder / "training.csv")
            validation = pd.read_csv(folder / "validation.csv")

            assert config["seed"] == seed
            assert config["steps"] == 80000
            assert config["algorithm"] == "ddqn"
            assert config["device"] == "cpu"
            assert config["feature_set"] == "base"
            assert config["lr"] == 0.0001
            assert config["epsilon_min"] == 0.1

            assert training.iloc[-1]["global_step"] == 80000
            assert training.iloc[-1]["updates"] == 19751

            if alpha is not None:
                assert config["replay"] == "per"
                assert config["per_alpha"] == alpha
                assert config["per_beta_start"] == 0.4
                assert config["per_beta_end"] == 1.0
                assert config["window"] == "V4"

            agent = validation.loc[validation["agent"] == "DDQN"]

            assert len(agent) == 1
            row = agent.iloc[0].to_dict()

            assert row["seed"] == seed
            assert row["steps"] == 743

            assert sum(row[f"action_{i}_count"] for i in range(5)) == 743

            rows.append(
                {
                    "experiment": experiment,
                    "alpha": alpha,
                    "run": run,
                    **row,
                    "training_reward": training["total_reward"].sum(),
                    "final_episode_loss": training.iloc[-1]["mean_loss"],
                }
            )

    comparison = pd.DataFrame(rows)

    comparison["return_pct"] = comparison["portfolio_return"] * 100
    comparison["excess_pct"] = comparison["excess_return"] * 100

    summary = (
        comparison.groupby("experiment")
        .agg(
            runs=("seed", "count"),
            mean_return_pct=("return_pct", "mean"),
            std_return_pct=("return_pct", "std"),
            min_return_pct=("return_pct", "min"),
            max_return_pct=("return_pct", "max"),
            mean_excess_pct=("excess_pct", "mean"),
            mean_action_changes=("action_changes", "mean"),
        )
        .sort_values("mean_return_pct", ascending=False)
        .reset_index()
    )

    paired = comparison.pivot(
        index="experiment",
        columns="seed",
        values="return_pct",
    )

    gains = paired.subtract(paired.loc["E5d"], axis=1)
    gains["mean_gain"] = gains.mean(axis=1)

    outputs = [
        RESULTS / "E8_comparison.csv",
        RESULTS / "E8_summary.csv",
        RESULTS / "E8_gains_vs_E5d.csv",
        FIGURES / "returns_by_seed.png",
        FIGURES / "mean_returns.png",
        FIGURES / "action_changes.png",
    ]

    if any(path.exists() for path in outputs):
        raise FileExistsError("E8 output already exists")

    FIGURES.mkdir(parents=True, exist_ok=True)

    comparison.to_csv(outputs[0], index=False)
    summary.to_csv(outputs[1], index=False)
    gains.to_csv(outputs[2])

    ax = paired.reindex(EXPERIMENTS).plot.bar(figsize=(10, 6))
    ax.axhline(0, color="black", linewidth=0.8)
    ax.set_ylabel("Portfolio return (%)")
    ax.set_title("E8 - Returns by seed on V4")
    plt.tight_layout()
    plt.savefig(outputs[3], dpi=200)
    plt.close()

    ax = summary.set_index("experiment")["mean_return_pct"].plot.bar(figsize=(10, 6))

    ax.axhline(0, color="black", linewidth=0.8)
    ax.set_ylabel("Mean return (%)")
    ax.set_title("E8 - Mean portfolio return on V4")
    plt.tight_layout()
    plt.savefig(outputs[4], dpi=200)
    plt.close()

    ax = summary.set_index("experiment")["mean_action_changes"].plot.bar(
        figsize=(10, 6)
    )

    ax.set_ylabel("Mean action changes")
    ax.set_title("E8 - Trading activity on V4")
    plt.tight_layout()
    plt.savefig(outputs[5], dpi=200)
    plt.close()

    print("\n===== E8 SUMMARY =====")
    print(summary.to_string(index=False))

    print("\n===== PAIRED GAINS VS E5d =====")
    print(gains.to_string())

    print("\nE8 ANALYSIS OK")


if __name__ == "__main__":
    main()

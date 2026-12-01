"""Synthétiser les effets financiers appariés par mois et par graine."""

import argparse
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from src.rl_trading.io import atomic_output_dir, require
from src.run_combined_experiment import ROOT
from studies.combined_audit import SEEDS, WINDOWS
from studies.evaluate_frozen import METRICS


def describe(data, keys):
    groups = data.groupby(keys)
    stats = groups[[*METRICS, *(f"delta_{m}" for m in METRICS), "abs_exposure"]].mean()
    stats["n"] = groups.size()
    stats["gain_median_pp"] = groups.delta_return_pct.median()
    stats["gain_sd_pp"] = groups.delta_return_pct.std()
    stats["return_sd_pp"] = groups.return_pct.std()
    stats["wins"] = data.delta_return_pct.gt(0).groupby([data[k] for k in keys]).sum()
    return stats.reset_index()


def plot_primary(data, phase, target: Path):
    primary = data.loc[data.primary]
    fig, axes = plt.subplots(1, 3, figsize=(11, 3.8), layout="constrained")
    for ax, metric, title, unit in zip(
        axes,
        ["return_pct", "fees_usdt", "drawdown_pct"],
        ["Rendement net", "Commissions", "Drawdown maximal"],
        ["points", "USDT", "points"],
        strict=True,
    ):
        grid = primary.pivot(index="window", columns="seed", values=f"delta_{metric}")
        x = np.arange(len(WINDOWS))
        for i, seed in enumerate(SEEDS):
            ax.scatter(
                x + (i - 1) * 0.12,
                grid.loc[list(WINDOWS), seed],
                marker=("o", "s", "^")[i],
                label=str(seed),
            )
        ax.axhline(0, color="grey", linewidth=0.8)
        ax.set(xticks=x, xticklabels=WINDOWS, title=title, ylabel=f"Écart ({unit})")
    axes[-1].legend(title="Graine")
    fig.suptitle(f"{phase} · Comparaison primaire, politique moins témoin")
    fig.savefig(target, dpi=160)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("phase", choices=["E15", "E16"])
    args = parser.parse_args()
    folder = ROOT / "results" / f"{args.phase.lower()}_frozen"
    data = pd.read_csv(
        folder / "analysis" / "paired.csv", dtype={"members": str, "reference": str}
    )
    keys = ["members", "method", "reference", "primary"]
    require(len(data.loc[data.primary]) == 12, "Comparaison primaire incomplète")
    with atomic_output_dir(folder / "diagnostics") as out:
        for name, grouping in (
            ("window", [*keys, "window"]),
            ("seed", [*keys, "seed"]),
            ("overall", keys),
        ):
            describe(data, grouping).to_csv(out / f"by_{name}.csv", index=False)
        plot_primary(data, args.phase, out / "comparaison_primaire.png")


if __name__ == "__main__":
    main()

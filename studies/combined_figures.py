"""Figures scientifiques de la campagne factorielle, à partir des audits internes."""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import TwoSlopeNorm

from studies.combined_audit import REFERENCES


def label(name):
    code = name.split("_")[1]
    reference = REFERENCES.get(code)
    return f"{code} · {reference}" if reference else code


def save(fig, path):
    fig.savefig(path, dpi=160, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def create_figures(finance, ranking, factors, folder: Path):
    folder.mkdir()
    ranking = ranking.sort_values("mean_return_pct", ascending=False)
    grid = finance.pivot_table(
        index="experiment", columns="window", values="return_pct"
    ).loc[ranking.experiment]
    fig, ax = plt.subplots(figsize=(7, 11), layout="constrained")
    bound = max(float(grid.abs().max().max()), 1e-8)
    im = ax.imshow(
        grid, aspect="auto", cmap="RdBu", norm=TwoSlopeNorm(0, -bound, bound)
    )
    ax.set_xticks(range(len(grid.columns)), grid.columns)
    ax.set_yticks(range(len(grid)), [label(e) for e in grid.index], fontsize=8)
    for i, row in enumerate(grid.to_numpy()):
        for j, val in enumerate(row):
            ax.text(
                j,
                i,
                f"{val:+.1f}",
                ha="center",
                va="center",
                fontsize=8,
                color="white" if abs(val) > 0.6 * bound else "#20252a",
            )
    ax.set_title("Rendement net par mois interne · moyenne sur trois graines")
    fig.colorbar(im, ax=ax, label="Rendement net (%)", shrink=0.65)
    save(fig, folder / "rendements_par_fenetre.png")

    fig, ax = plt.subplots(figsize=(9, 6), layout="constrained")
    pts = ax.scatter(
        ranking.mean_drawdown_pct,
        ranking.median_return_pct,
        c=ranking.mean_fees_usdt,
        cmap="viridis",
        s=70,
        edgecolors="#343434",
    )
    for row in ranking.itertuples():
        if row.pareto_median_drawdown_fees or row.experiment[-5:] in REFERENCES:
            ax.annotate(
                label(row.experiment),
                (row.mean_drawdown_pct, row.median_return_pct),
                xytext=(4, 4),
                textcoords="offset points",
                fontsize=7,
            )
    ax.axhline(0, color="grey", lw=0.8)
    ax.set(
        xlabel="Drawdown maximal moyen (%)",
        ylabel="Rendement médian (%)",
        title="Compromis entre rendement, drawdown et commissions",
    )
    fig.colorbar(pts, ax=ax, label="Commissions moyennes (USDT pour 1 000 initiaux)")
    save(fig, folder / "rendement_risque_couts.png")

    ordered = factors.sort_values(["order", "return_pct"])
    labels = [term.replace("factor_", "").replace(":", " et ") for term in ordered.term]
    fig, ax = plt.subplots(figsize=(8, 6), layout="constrained")
    ax.barh(
        labels,
        ordered.return_pct,
        color=np.where(ordered.return_pct >= 0, "#207961", "#ab503e"),
    )
    ax.axvline(0, color="#303030", lw=0.8)
    ax.set(
        xlabel="Contraste sur le rendement net (points)",
        title="Effets principaux et interactions à deux facteurs",
    )
    save(fig, folder / "effets_factoriels.png")

    seed = finance.pivot_table(
        index="experiment", columns="seed", values="return_pct"
    ).loc[grid.index]
    fig, ax = plt.subplots(figsize=(8, 11), layout="constrained")
    for seed_id, series in seed.items():
        ax.scatter(series, np.arange(len(series)), label=f"Graine {seed_id}", s=30)
    ax.set_yticks(range(len(seed)), [label(e) for e in seed.index], fontsize=8)
    ax.invert_yaxis()
    ax.axvline(0, lw=0.8, color="#555555")
    ax.set(
        xlabel="Rendement net moyen sur quatre fenêtres (%)",
        title="Sensibilité à la graine d'entraînement",
    )
    ax.legend(loc="lower right")
    save(fig, folder / "dispersion_par_graine.png")

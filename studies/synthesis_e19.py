"""Consolider les résultats archivés dans le commit scientifique v2.24."""

import argparse
import hashlib
import json
import re
import subprocess
from io import BytesIO
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from src.rl_trading.io import atomic_output_dir, require
from src.run_combined_experiment import ROOT

REV = "f3ce6335870f7d335c0e09d930e8f2ff48fffd5f"
BASE = "results/"
E14 = BASE + "combined_optimization/"
CONF = BASE + "confirmation_post_e16/execution/"
FIN = ["return_pct", "drawdown_pct", "fees_usdt", "turnover"]
TOPICS = {
    "B0": "DQN de référence",
    "E1": "Cible Double DQN",
    "E2": "Momentum",
    "E3": "Taux Adam",
    "E4": "Largeur du réseau",
    "E5": "Exploration",
    "E6": "Pénalité de rotation",
    "E7": "Combinaison taux et exploration",
    "Final": "Réentraînement E5d sur tout l'historique autorisé",
    "E8": "Replay priorisé",
    "E9": "Actualisation",
    "E10": "Positions",
    "E11": "Replay, minibatch, cible et fréquence",
    "E12": "Variables de marché",
    "E13": "Stratégie, budget, checkpoints, historique",
    "E14": "Cinq facteurs croisés",
    "E15": "Filtrage des décisions",
    "E16": "Ensembles",
    "E14bis": "Confirmation des filtres",
    "E17": "Architecture Dueling",
}


class Archive:
    def __init__(self):
        tree = subprocess.check_output(["git", "ls-tree", "-rz", REV], cwd=ROOT)
        self.blobs = {}
        self.used = {}
        for line in tree.split(b"\0")[:-1]:
            header, path = line.split(b"\t", 1)
            self.blobs[path.decode()] = header.split()[-1].decode()

    def read(self, path):
        data = (ROOT / path).read_bytes()
        # Git conserve les fins de ligne canoniques des sources textuelles.
        lf = data.replace(b"\r\n", b"\n")
        for raw in (data, lf):
            git_id = hashlib.sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest()
            if git_id == self.blobs[path]:
                self.used[path] = (git_id, hashlib.sha256(raw).hexdigest())
                return data
        raise ValueError(f"Source différente du commit de référence : {path}")

    def csv(self, path, **options):
        return pd.read_csv(BytesIO(self.read(path)), **options)


def register(archive):
    controls = set(archive.csv(E14 + "reproduction_controls.csv").run_id)
    logs = []
    for path in sorted(archive.blobs):
        if not path.startswith(BASE) or not path.endswith("/training.csv"):
            continue
        name = path.split("/")[-2]
        if "smoke" in name or name in controls:
            continue
        match = re.search(r"E14bis2|E\d+|B0", name)
        phase = match[0].replace("E14bis2", "E14bis") if match else "Final"
        require(match is not None or name == "final", "Historique hors plan")
        history = archive.csv(path)
        require(
            history.global_step.is_monotonic_increasing
            and history.episode_steps.sum() == history.global_step.iloc[-1],
            path,
        )
        logs.append((phase, name, int(history.global_step.iloc[-1]), path))
    runs = pd.DataFrame(logs, columns=["phase", "run", "interactions", "source"])
    require(runs.run.is_unique and len(controls) == 6, "Identifiants ou contrôles")
    counts = runs.groupby("phase").interactions.agg(["size", "sum"])
    rows = []
    for phase, hypothesis in TOPICS.items():
        n, budget = counts.loc[phase] if phase in counts.index else (0, 0)
        rows.append(
            dict(
                phase=phase, hypothese=hypothesis, entrainements=n, interactions=budget
            )
        )
    table = pd.DataFrame(rows)
    require(
        table.entrainements.sum() == 1015 and table.interactions.sum() == 84560000,
        "Écart du cumul v2.24",
    )
    table["graines"] = np.select(
        [table.phase == "E14bis", table.phase == "Final"],
        ["45-51", "42"],
        default="42-44",
    )
    table["fenetres"] = table.phase.map(dict.fromkeys(["E2", "E4", "E6"], "V4")).fillna(
        "V1 à V4 (selon variante)"
    )
    table.loc[table.phase == "Final", "fenetres"] = "Mois officiel, août-septembre 2026"
    table["statut"] = "Exploration interne"
    table.loc[table.phase == "Final", "statut"] = "Remise gelée 10ce550 (2026-11-28)"
    table.loc[table.phase == "E14bis", "statut"] = "Confirmation sur nouvelles graines"
    table["temoin"] = [
        "Règles simples",
        "B0",
        *(["E1"] * 6),
        "Marché",
        "E5d",
        "E5d",
        "E5d",
        "E5d",
        "E5d",
        "E5d / Last",
        "Six références historiques",
        "Glouton du même poids",
        "Membres et candidats E15",
        "Contrastes fixés",
        "E10d glouton",
    ]
    table["evaluations_du_protocole"] = table.phase.map(
        {"Final": 10, "E14": 384, "E15": 144, "E16": 48, "E14bis": 168, "E17": 12}
    ).astype("Int64")
    table["gel_officiel"] = "10ce550 / 2026-11-28"
    table["source_compteur"] = "entrainements_uniques.csv"
    return table, runs


def stats(group):
    r = group.return_pct
    require(group[["window", "seed"]].duplicated().sum() == 0, "Bloc répété")
    high = group.loc[r.idxmax()]
    low = group.loc[r.idxmin()]
    return dict(
        n=len(r),
        mean_pct=r.mean(),
        median_pct=r.median(),
        sd_pp=r.std(),
        min_pct=r.min(),
        min_window=low.window,
        min_seed=low.seed,
        max_pct=r.max(),
        max_window=high.window,
        max_seed=high.seed,
        n_max=int((r == r.max()).sum()),
        worst_window_mean_pct=group.groupby("window").return_pct.mean().min(),
    )


def early(archive):
    rows = []
    selection = BASE + "B0_E1_E2_E3_E4_E5_E6_E7_comparison.csv"
    for scope, path, label in [
        ("Sélection V4", selection, "experiment"),
        ("Robustesse", BASE + "R_comparison.csv", "experiment"),
        ("Règle", BASE + "R_baselines.csv", "agent"),
    ]:
        frame = archive.csv(path).assign(return_pct=lambda x: 100 * x.portfolio_return)
        if "window" not in frame:
            frame["window"] = "V4"
        for name, g in frame.groupby(label):
            rows.append(dict(protocole=scope, agent=name, source=path, **stats(g)))
            if scope == "Règle":
                rows.append(
                    dict(
                        protocole="Règle V4",
                        agent=name,
                        source=path,
                        **stats(g[g.window == "V4"]),
                    )
                )
    return pd.DataFrame(rows)


def levers(archive):
    parts = []
    for path in sorted(archive.blobs):
        if not re.fullmatch(r"results/[a-z_]+_diagnostics/run_summary\.csv", path):
            continue
        x = archive.csv(path)
        if "policy" in x and "checkpoint" in path:
            x["experiment"] = "E13i " + x.policy.astype(str)
        x["source"] = path
        parts.append(x)
    raw = pd.concat(parts, ignore_index=True)
    keys = ["experiment", "window", "seed"]
    for col in ["total_return", "max_drawdown", "commissions", "cumulative_turnover"]:
        require(
            raw.groupby(keys)[col].agg(lambda s: s.max() - s.min()).max() < 1e-8,
            f"Diagnostic historique divergent {col}",
        )
    raw = raw.drop_duplicates(keys).assign(return_pct=lambda x: 100 * x.total_return)
    control = raw.loc[raw.experiment == "E5d"].set_index(["window", "seed"])
    rows = []
    for name, g in raw.groupby("experiment"):
        require(len(g) == 12, name)
        rows.append(
            dict(
                agent=name,
                reference_commune="E5d",
                gain_vs_e5d_pp=(
                    g.set_index(["window", "seed"]).return_pct - control.return_pct
                ).mean(),
                source=g.source.iloc[0],
                **stats(g),
                drawdown_pct=100 * g.max_drawdown.mean(),
                fees_usdt=g.commissions.mean(),
                turnover=g.cumulative_turnover.mean(),
                interest_usdt=g.net_interest_effect.mean(),
                sharpe_h=g.hourly_sharpe_rf0.mean(),
                valid_sharpe=g.hourly_sharpe_rf0.count(),
                sortino_h=g.hourly_sortino_rf0.mean(),
                valid_sortino=g.hourly_sortino_rf0.count(),
            )
        )
    return pd.DataFrame(rows)


def factorial(archive):
    path = E14 + "diagnostics/financial_runs.csv"
    raw = archive.csv(path)
    rows = []
    for name, g in raw.groupby("experiment"):
        rows.append(
            dict(
                type="configuration",
                terme=name,
                source=path,
                **stats(g),
                **g[FIN].mean().to_dict(),
            )
        )
    table = pd.DataFrame(rows).sort_values("mean_pct", ascending=False)
    table["rang_moyenne"] = range(1, len(table) + 1)
    effects = E14 + "diagnostics/factor_effects_paired.csv"
    terms = archive.csv(effects)
    require(len(raw) == 384 and len(table) == 32 and len(terms) == 15 * 12, "Plan E14")
    contrasts = terms.groupby("term")[FIN].mean().rename_axis("terme").reset_index()
    return pd.concat(
        [table, contrasts.assign(type="effet ou interaction", source=effects)],
        ignore_index=True,
    )


def policies(archive):
    rows = []
    for phase in ("E15", "E16"):
        path = f"results/{phase.lower()}_frozen/analysis/paired.csv"
        df = archive.csv(path, dtype={"members": str, "reference": str})
        for (members, method, ref), g in df.groupby(["members", "method", "reference"]):
            rows.append(
                dict(
                    phase=phase,
                    policy=members + "/" + method,
                    reference=ref,
                    source=path,
                    **stats(g),
                    **g[FIN].mean().to_dict(),
                    **g[["delta_" + k for k in FIN]].mean().to_dict(),
                    **g[[k + "_ref" for k in FIN]].mean().to_dict(),
                    primary=bool(g.primary.all()),
                )
            )
    other = "results/e16_frozen/comparaison_e15/global.csv"
    rows.extend(
        dict(
            phase="E16 vs E15",
            policy=r["ensemble"],
            reference=r["candidat_e15"],
            source=other,
            **{k: r[k] for k in ["n", *FIN, *["delta_" + k for k in FIN]]},
        )
        for r in archive.csv(other).to_dict("records")
    )
    finances = CONF + "finances.csv"
    for (code, method), g in archive.csv(finances, dtype={"code": str}).groupby(
        ["code", "method"]
    ):
        rows.append(
            dict(
                phase="E14bis",
                policy=code + "/" + method,
                source=finances,
                **stats(g),
                **g[FIN].mean().to_dict(),
            )
        )
    analysis = CONF + "analyse.json"
    for name, a in json.loads(archive.read(analysis)).items():
        cand, ref = name.split(" vs ")
        rows.append(
            dict(
                phase="E14bis contraste",
                policy=cand,
                reference=ref,
                source=analysis,
                n=28,
                primary="decision" in a,
                **{"delta_" + k: v for k, v in a["moyennes"].items()},
                low95=a["ic95"][0],
                high95=a["ic95"][1],
                decision=a.get("decision"),
                **{"sans_" + k: v for k, v in a["retraits"].items()},
            )
        )
    return pd.DataFrame(rows)


def official(archive):
    delivery = "eval/evaluation_results.csv"
    costs = BASE + "cost_analysis/official/cost_summary.csv"
    risk = BASE + "analysis/official/risk_metrics.csv"
    table = archive.csv(delivery).merge(
        archive.csv(costs), on="episode", validate="1:1"
    )
    risks = archive.csv(risk).pivot(
        index="episode", columns="series", values="max_drawdown"
    )
    table = table.merge(
        100 * risks.add_prefix("drawdown_pct_"), on="episode", validate="1:1"
    )
    require(len(table) == 10 and table.steps.eq(743).all(), "Remise officielle")
    np.testing.assert_allclose(
        table.portfolio_return, table.net_return, rtol=0, atol=0.000051
    )
    np.testing.assert_allclose(
        table.net_pnl,
        table.holding_pnl - table.commissions + table.net_interest_effect,
        atol=1e-8,
    )
    return table.assign(source_remise=delivery, source_risque=risk, source_couts=costs)


def new_figures(out, t2, t3):
    plt.switch_backend("Agg")
    fig, ax = plt.subplots(figsize=(10, 3.8), layout="constrained")
    for i, name in enumerate(["V1", "V2", "V3", "V4"]):
        ax.barh(i, 8 + i, color="#47687c")
        ax.barh(i, 1, left=8 + i, color="#e7a545")
        ax.text(8.5 + i, i, name, ha="center", va="center")
    ax.axvspan(12, 13, color="#6675ac", alpha=0.32)
    ax.set_xticks(
        [0, 8, 9, 10, 11, 12, 13],
        ["août 25", "avr. 26", "mai", "juin", "juil.", "août", "sept."],
    )
    ax.set_yticks(range(4), ["V1", "V2", "V3", "V4"])
    ax.invert_yaxis()
    ax.set(
        title="Fenêtres internes réutilisées et mois officiel réservé",
        xlabel=(
            "17 du mois (UTC) · bleu : entraînement · ocre : validation\n"
            "V1 à V4 : exploration 42-44 puis confirmation 45-51\n"
            "Évaluation officielle après gel du modèle E5d (10ce550)"
        ),
    )
    ax.text(12.5, 1.5, "Mois\nofficiel", ha="center")
    fig.savefig(out / "chronologie.png", dpi=180)
    plt.close(fig)
    fig, ax = plt.subplots(figsize=(8, 4.4), layout="constrained")
    g = t2[t2.protocole.isin(["Robustesse", "Règle"])].sort_values("mean_pct")
    ax.barh(g.agent, g.mean_pct, xerr=g.sd_pp, color="#497587", capsize=3)
    ax.axvline(0, color="black", lw=0.8)
    ax.set(
        title="Baselines et candidats initiaux sur V1 à V4",
        xlabel="Rendement net moyen (%) et écart-type des 12 cellules (points)",
    )
    fig.savefig(out / "baselines.png", dpi=180)
    plt.close(fig)
    fig, ax = plt.subplots(figsize=(8, 5), layout="constrained")
    plot = ax.scatter(
        t3.drawdown_pct,
        t3.mean_pct,
        c=t3.fees_usdt,
        cmap="viridis",
        s=48,
        edgecolors="white",
        linewidths=0.5,
    )
    for g in t3[
        t3.agent.isin(["E5d", "E8b", "E10d", "E12d", "E13j", "E13i Best"])
    ].itertuples():
        ax.annotate(
            g.agent,
            (g.drawdown_pct, g.mean_pct),
            xytext=(4, 4),
            textcoords="offset points",
        )
    ax.axhline(0, color="grey", lw=0.8)
    ax.set(
        xlabel="Drawdown maximal moyen (%)",
        ylabel="Rendement net moyen (%)",
        title="Compromis sur 12 cellules par politique · E8 à E13 et références",
    )
    fig.colorbar(plot, ax=ax, label="Commissions moyennes (USDT sur 1 000)")
    fig.savefig(out / "compromis.png", dpi=180)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "results/e19")
    args = parser.parse_args()
    archive = Archive()
    t1, runs = register(archive)
    t2, t3 = early(archive), levers(archive)
    path = "results/e17_dueling/diagnostics/finances_appariees.csv"
    tables = {
        "T1_registre": t1,
        "T2_baselines": t2,
        "T3_leviers": t3,
        "T4_factoriel": factorial(archive),
        "T5_decisions": policies(archive),
        "T6_dueling": archive.csv(path).assign(source=path),
        "T7_officiel": official(archive),
    }
    with atomic_output_dir(args.output) as out:
        for name, table in tables.items():
            table.to_csv(out / (name + ".csv"), index=False)
        runs.to_csv(out / "entrainements_uniques.csv", index=False)
        pd.DataFrame(
            [(p, *v) for p, v in sorted(archive.used.items())],
            columns=["source", "git_blob", "sha256_git"],
        ).to_csv(out / "sources.csv", index=False)
        new_figures(out, t2, t3)


if __name__ == "__main__":
    main()

"""Comparaisons préétablies sur les sept nouvelles graines appariées."""

import numpy as np
import pandas as pd

from src.rl_trading.io import require, write_json
from src.run_combined_batch import atomic_csv
from studies.combined_audit import WINDOWS
from studies.confirm_combined import NEW_SEEDS
from studies.prepare_post_e16 import POLICIES

FINANCIAL = ["return_pct", "drawdown_pct", "fees_usdt", "turnover"]
EPS = 1e-9
CONTRASTS = (
    ("00000/combine", "00000/glouton"),
    ("00000/confirmation", "00000/glouton"),
    ("11010/seuil", "11010/glouton"),
    ("11010/seuil", "01000/glouton"),
    ("11010/seuil", "00000/combine"),
    ("00000/combine", "01000/glouton"),
)


def describe(delta):
    gains = delta.return_pct.unstack("window").reindex(index=NEW_SEEDS, columns=WINDOWS)
    require(
        gains.shape == (7, 4) and np.isfinite(gains).all().all(), "Paires incomplètes"
    )
    seeds = gains.mean(axis=1)
    windows = gains.mean()
    rng = np.random.default_rng(20261201)
    draws = rng.choice(seeds.to_numpy(), size=(10000, 7), replace=True).mean(axis=1)
    low, high = np.quantile(draws, [0.025, 0.975])
    omissions = {str(seed): float(seeds.drop(seed).mean()) for seed in NEW_SEEDS}
    checks = {
        "bootstrap": bool(low > EPS),
        "fenetres": int((windows > EPS).sum()) >= 3,
        "graines": int((seeds > EPS).sum()) >= 4,
        "retraits": min(omissions.values()) > EPS,
        "frais": bool(delta.fees_usdt.mean() < -EPS),
        "turnover": bool(delta.turnover.mean() < -EPS),
        "drawdown": bool(delta.drawdown_pct.mean() <= EPS),
    }
    return {
        "moyennes": delta.mean().to_dict(),
        "mediane_gain": float(delta.return_pct.median()),
        "ecart_type_gain": float(delta.return_pct.std()),
        "pire_gain": float(delta.return_pct.min()),
        "pire_paire": list(map(str, delta.return_pct.idxmin())),
        "graines": seeds.to_dict(),
        "fenetres": windows.to_dict(),
        "retraits": omissions,
        "minimum_retraits": min(omissions.values()),
        "ic95": [float(low), float(high)],
        "criteres": checks,
    }


def analyze(data, dest):
    keys = ["policy", "seed", "window"]
    table = data.assign(policy=data.code + "/" + data.method).set_index(keys)
    expected = pd.MultiIndex.from_product(
        [["/".join(p) for p in POLICIES], NEW_SEEDS, WINDOWS], names=keys
    )
    require(
        table.index.is_unique
        and table.index.sort_values().equals(expected.sort_values()),
        "Identités financières incorrectes",
    )
    require(np.isfinite(table[FINANCIAL]).all().all(), "Résultat financier non fini")
    report, details = {}, []
    for candidate, reference in CONTRASTS:
        delta = table.loc[candidate, FINANCIAL] - table.loc[reference, FINANCIAL]
        delta = delta.mask(delta.abs() <= EPS, 0)
        name = f"{candidate} vs {reference}"
        report[name] = describe(delta)
        details.append(delta.assign(contraste=name).reset_index())
    primary = next(iter(report.values()))
    primary["decision"] = (
        "confirmé sur ces fenêtres"
        if all(primary["criteres"].values())
        else "critères non atteints"
    )
    atomic_csv(pd.concat(details, ignore_index=True), dest / "paires.csv")
    metrics = [*FINANCIAL, "abs_exposure", "net_exposure"]
    aggregations = dict.fromkeys(metrics, "mean")
    aggregations["terminated"] = "sum"
    for level in ("seed", "window"):
        grouped = table.groupby(["policy", level]).agg(aggregations).reset_index()
        atomic_csv(grouped, dest / f"par_{level}.csv")
    write_json(dest / "analyse.json", report)
    return report

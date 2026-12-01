"""Comparaisons appariées, contrastes factoriels et diagnostics de sensibilité."""

from itertools import combinations

import pandas as pd

from src.rl_trading.io import require
from studies.combined_audit import FACTORS, REFERENCES

BLOCK = ["window", "seed"]
METRICS = ["return_pct", "drawdown_pct", "fees_usdt", "turnover"]


def paired(finance, reference):
    ref = finance.loc[finance.experiment.eq(reference), [*BLOCK, *METRICS]]
    columns = {key: f"ref_{key}" for key in METRICS}
    pairs = finance.merge(ref.rename(columns=columns), on=BLOCK, validate="many_to_one")
    require(len(pairs) == len(finance), f"Paires manquantes {reference}")
    for key in METRICS:
        pairs[f"delta_{key}"] = pairs[key] - pairs[f"ref_{key}"]
    pairs["win"] = pairs.delta_return_pct.gt(1e-8)
    pairs["tie"] = pairs.delta_return_pct.abs().le(1e-8)
    return pairs


def summarize(finance, keys):
    return finance.groupby(keys, as_index=False).agg(
        n=("run_id", "size"),
        mean_return_pct=("return_pct", "mean"),
        median_return_pct=("return_pct", "median"),
        std_return_pp=("return_pct", "std"),
        worst_return_pct=("return_pct", "min"),
        best_return_pct=("return_pct", "max"),
        mean_excess_pp=("excess_pct", "mean"),
        mean_drawdown_pct=("drawdown_pct", "mean"),
        worst_drawdown_pct=("drawdown_pct", "max"),
        mean_fees_usdt=("fees_usdt", "mean"),
        mean_turnover=("turnover", "mean"),
        mean_holding_usdt=("holding_pnl_usdt", "mean"),
        mean_interest_usdt=("interest_usdt", "mean"),
        mean_net_usdt=("net_pnl_usdt", "mean"),
        mean_cash_pct=("cash_pct", "mean"),
        mean_short_pct=("short_pct", "mean"),
        mean_exposure=("net_exposure", "mean"),
        mean_abs_exposure=("abs_exposure", "mean"),
        mean_dominant_action_pct=("dominant_action_pct", "mean"),
        hourly_sharpe_rf0=("hourly_sharpe_rf0", "mean"),
        valid_sharpe=("hourly_sharpe_rf0", "count"),
        hourly_sortino_rf0=("hourly_sortino_rf0", "mean"),
        valid_sortino=("hourly_sortino_rf0", "count"),
    )


def comparisons(finance, references):
    details = []
    summaries = []
    for code, name in references.items():
        p = paired(finance, code)
        p["reference"] = name
        details.append(
            p[
                [
                    "run_id",
                    "experiment",
                    *BLOCK,
                    "reference",
                    *[f"delta_{k}" for k in METRICS],
                    "win",
                    "tie",
                ]
            ]
        )
        summary = p.groupby(["experiment", "reference"], as_index=False).agg(
            n=("win", "size"),
            wins=("win", "sum"),
            ties=("tie", "sum"),
            mean_gain_pp=("delta_return_pct", "mean"),
            median_gain_pp=("delta_return_pct", "median"),
            worst_gain_pp=("delta_return_pct", "min"),
            delta_dd_pp=("delta_drawdown_pct", "mean"),
            delta_fees_usdt=("delta_fees_usdt", "mean"),
            delta_turnover=("delta_turnover", "mean"),
        )
        summaries.append(summary)
    return pd.concat(details, ignore_index=True), pd.concat(
        summaries, ignore_index=True
    )


def factorial_contrasts(finance, rows):
    """Calculer chaque contraste au sein de chaque couple fenêtre-graine."""
    data = finance.merge(rows[["run_id", *FACTORS]], on="run_id", validate="one_to_one")
    parts = []
    for order in (1, 2):
        for factors in combinations(FACTORS, order):
            means = data.groupby([*BLOCK, *factors])[METRICS].mean()
            levels = list(factors)
            if order == 1:
                result = means.xs(1, level=factors[0]) - means.xs(0, level=factors[0])
            else:
                result = (
                    means.xs((1, 1), level=levels)
                    - means.xs((1, 0), level=levels)
                    - means.xs((0, 1), level=levels)
                    + means.xs((0, 0), level=levels)
                )
            parts.append(
                result.reset_index().assign(order=order, term=":".join(factors))
            )
    return pd.concat(parts, ignore_index=True)


def stability(finance, global_table):
    """Sensibilité par mois et configurations non dominées sur trois axes."""
    by_window = finance.groupby(["experiment", "window"]).return_pct.mean().unstack()
    out = global_table.set_index("experiment").copy()
    out["positive_windows"] = by_window.gt(0).sum(axis=1)
    out["worst_window_pct"] = by_window.min(axis=1)
    out["worst_leave_one_month_out_pct"] = (
        by_window.sum(axis=1) - by_window.max(axis=1)
    ) / (by_window.shape[1] - 1)
    axes = out[["median_return_pct", "mean_drawdown_pct", "mean_fees_usdt"]].copy()
    axes["median_return_pct"] *= -1
    out["pareto_median_drawdown_fees"] = [
        not (axes.le(row).all(axis=1) & axes.lt(row).any(axis=1)).any()
        for _, row in axes.iterrows()
    ]
    return out.reset_index()


def export_tables(finance, rows, out):
    finance.to_csv(out / "financial_runs.csv", index=False)
    global_table = stability(finance, summarize(finance, ["experiment"]))
    global_table.to_csv(out / "financial_global.csv", index=False)
    for key in BLOCK:
        summarize(finance, ["experiment", key]).to_csv(
            out / f"financial_by_{key}.csv", index=False
        )
    details, ref = comparisons(finance, {f"E14_{k}": v for k, v in REFERENCES.items()})
    details.to_csv(out / "paired_runs.csv", index=False)
    ref.to_csv(out / "paired_references.csv", index=False)
    contrasts = factorial_contrasts(finance, rows)
    contrasts.to_csv(out / "factor_effects_paired.csv", index=False)
    factors = contrasts.groupby(["order", "term"], as_index=False)[METRICS].mean()
    factors.to_csv(out / "factor_effects_financial.csv", index=False)
    contrasts.groupby(["term", "window"], as_index=False)[METRICS].mean().to_csv(
        out / "factor_effects_by_window.csv", index=False
    )
    return global_table, factors

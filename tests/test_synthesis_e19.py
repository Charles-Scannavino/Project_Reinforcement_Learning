import numpy as np
import pandas as pd

from studies.synthesis_e19 import E14, ROOT

OUT = ROOT / "results/e19"


def test_unique_training_counts_and_reused_controls():
    logs = pd.read_csv(OUT / "entrainements_uniques.csv")
    t1 = pd.read_csv(OUT / "T1_registre.csv").set_index("phase")
    observed = logs.groupby("phase").interactions.agg(["size", "sum"])
    assert logs.run.is_unique
    pd.testing.assert_series_equal(
        observed["size"], t1.loc[observed.index, "entrainements"], check_names=False
    )
    assert logs.interactions.sum() == t1.interactions.sum() == 84_560_000
    e14 = pd.read_csv(ROOT / E14 / "progress.csv")
    assert set(logs.query("phase=='E14'").run) == set(e14.query("source=='new'").run_id)
    assert len(logs) == 1015


def test_factorial_effects_against_cell_means():
    table = pd.read_csv(OUT / "T4_factoriel.csv")
    factors = table[table.type == "configuration"].copy()
    levels = factors.terme.str.removeprefix("E14_")
    columns = ["return_pct", "drawdown_pct", "fees_usdt", "turnover"]
    for i, key in enumerate("ABCDE"):
        factors[key] = levels.str[i]
    for row in table[table.type != "configuration"].itertuples():
        names = [s[-1] for s in row.terme.split(":")]
        means = factors.groupby(names)[columns].mean()
        if len(names) == 1:
            expected = means.loc["1"] - means.loc["0"]
        else:
            expected = (
                means.loc["1", "1"]
                - means.loc["1", "0"]
                - means.loc["0", "1"]
                + means.loc["0", "0"]
            )
        np.testing.assert_allclose(
            expected, [getattr(row, c) for c in columns], atol=1e-10
        )


def test_official_table_preserves_submission():
    frozen = pd.read_csv(ROOT / "eval/evaluation_results.csv")
    table = pd.read_csv(OUT / "T7_officiel.csv")
    pd.testing.assert_frame_equal(table[frozen.columns], frozen)
    assert table.episode.is_unique
    assert len(table) == 10
    np.testing.assert_allclose(
        table.holding_pnl - table.commissions + table.net_interest_effect,
        table.net_pnl,
        atol=1e-8,
    )

import itertools

import numpy as np
import pandas as pd
import pytest

from studies.analyze_confirmation import seed_interval
from studies.combined_audit import FACTORS, WINDOWS
from studies.combined_financial import read_action_counts
from studies.combined_stats import METRICS, factorial_contrasts, paired
from studies.confirm_combined import ANCHORS, NEW_SEEDS, shortlist


def test_read_action_counts_from_mixed_width_csv():
    row = {"action_0_count": "694.0", "action_1_count": 49, "action_2_count": ""}
    assert read_action_counts(row, 2) == {"action_0_count": 694, "action_1_count": 49}
    with pytest.raises(ValueError, match="Effectif invalide"):
        read_action_counts({"action_0_count": "3.5"}, 1)


def test_factorial_effects_pair_each_window_and_seed():
    plan, metrics = [], []
    for window, seed, bits in itertools.product(
        ("V1", "V2"), (42, 43), itertools.product((0, 1), repeat=5)
    ):
        rid = f"{window}_{seed}_{bits}"
        a, b = bits[:2]
        y = 4 * a + 3 * b + 2 * a * b + seed + (window == "V2") * 20
        plan.append({"run_id": rid, **dict(zip(FACTORS, bits, strict=True))})
        metrics.append(
            {"run_id": rid, "window": window, "seed": seed, **dict.fromkeys(METRICS, y)}
        )
    effects = factorial_contrasts(pd.DataFrame(metrics), pd.DataFrame(plan))
    assert len(effects) == 4 * 15
    for term, value in (
        ("factor_A", 5),
        ("factor_B", 4),
        ("factor_A:factor_B", 2),
        ("factor_C", 0),
        ("factor_A:factor_E", 0),
    ):
        rows = effects.loc[effects.term == term]
        assert len(rows) == 4
        np.testing.assert_array_equal(rows.return_pct, np.full(4, value))


def test_pairs_reject_incomplete_reference():
    rows = pd.DataFrame(
        [
            {
                "experiment": "E5d",
                "window": "V1",
                "seed": 42,
                **dict.fromkeys(METRICS, 0),
            },
            {
                "experiment": "agent",
                "window": "V2",
                "seed": 42,
                **dict.fromkeys(METRICS, 3),
            },
        ]
    )
    with pytest.raises(ValueError, match="Paires manquantes"):
        paired(rows, "E5d")


def test_shortlist_uses_risk_costs_and_window_consistency():
    rows = pd.DataFrame(
        [
            {
                "experiment": f"E14_{c:05b}",
                "mean_return_pct": 0.0,
                "median_return_pct": 0.0,
                "mean_drawdown_pct": 10.0,
                "mean_fees_usdt": 10.0,
                "positive_windows": 0,
                "worst_window_pct": -4.0,
            }
            for c in range(32)
        ]
    ).set_index("experiment", drop=False)
    for code, mean, dd, fees, worst in [
        ("11000", 3, 5, 6, -1),
        ("11001", 8, 8, 15, -3),
        ("11111", 100, 25, 30, -10),
    ]:
        rows.loc[
            f"E14_{code}",
            [
                "mean_return_pct",
                "median_return_pct",
                "mean_drawdown_pct",
                "mean_fees_usdt",
                "positive_windows",
                "worst_window_pct",
            ],
        ] = [
            mean,
            1,
            dd,
            fees,
            3,
            worst,
        ]
    selection = shortlist(rows.reset_index(drop=True))
    assert selection == {**ANCHORS, "robuste": "11000", "rendement": "11001"}


def test_seed_interval_keeps_four_windows_together():
    pairs = pd.DataFrame(
        [
            {"seed": s, "window": w, "delta_return_pct": v}
            for s in NEW_SEEDS
            for w, v in zip(WINDOWS, [-5, 1, 1, 7], strict=True)
        ]
    )
    assert seed_interval(pairs) == (1, 1)
    with pytest.raises(ValueError, match="Paire de confirmation absente"):
        seed_interval(pairs.iloc[1:])

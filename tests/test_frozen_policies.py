import itertools

import numpy as np
import pandas as pd
import pytest
import torch

from studies.combined_audit import SEEDS, WINDOWS
from studies.evaluate_frozen import METRICS, comparisons, design
from studies.frozen_policies import FrozenPolicy, relative_scores


def test_qualified_action_must_persist_and_restarts_after_a_weak_signal():
    policy = FrozenPolicy([None], [-1, 0, 1], "combine")
    strong = [[0, 0.8, 1]]
    weak = [[0, 0.95, 1]]
    assert [policy.select(q) for q in (strong, weak, strong, strong)] == [1, 1, 1, 2]
    with pytest.raises(ValueError, match="invalides"):
        policy.select([[0, np.nan, 1]])


def test_threshold_and_persistence_have_distinct_behavior():
    strong = [[0, 0.8, 1]]
    weak = [[0, 0.95, 1]]
    threshold = FrozenPolicy([None], [-1, 0, 1], "seuil")
    persistence = FrozenPolicy([None], [-1, 0, 1], "confirmation")
    assert threshold.select(weak) == 1
    assert threshold.select(strong) == 2
    assert [persistence.select(weak) for _ in range(2)] == [1, 2]


def test_ensemble_normalization_and_ties_preserve_position():
    tied = [[1, 0, 0], [0, 2, 0], [0, 0, 6]]
    for method in ("vote", "moyenne_q"):
        policy = FrozenPolicy([None] * 3, [-1, 0, 1], method)
        assert policy.select(tied) == 1
        assert policy.select([[1, 0, 0], [4, 3, 0], [0, 0, 0]]) == 0
        assert policy.select(tied) == 0
    scaled = np.array(tied) * [[3], [11], [0.2]] + [[7], [-8], [0]]
    np.testing.assert_allclose(
        relative_scores(scaled), relative_scores(np.array(tied, float))
    )


def test_frozen_network_uses_environment_state():
    model = torch.nn.Identity()
    policy = FrozenPolicy([model], [-1, 0, 1], "seuil")
    assert policy.choose_action_eval(np.array([0.3, 0, 2])) == 2
    assert policy.choose_action_eval(np.array([1.5, 0.2, 0])) == 0


@pytest.mark.parametrize(
    ("phase", "episodes", "members"), [("E15", 144, 1), ("E16", 48, 3)]
)
def test_development_only_design(phase, episodes, members):
    plan = design(phase)
    assert len(set(plan)) == len(plan) == episodes
    assert all(
        len(group) == members and window in WINDOWS and seed in SEEDS
        for group, _, window, seed in plan
    )


def test_ensemble_pairs_against_each_member_and_uses_designated_reference():
    rows, refs = [], []
    for window, seed in itertools.product(WINDOWS, SEEDS):
        record = {"window": window, "seed": seed, **dict.fromkeys(METRICS, 10.0)}
        refs.extend(
            {**record, "experiment": f"E14_{code}"}
            for code in ("01000", "11010", "11000")
        )
        rows.append(
            {
                **record,
                "members": "01000+11010+11000",
                "method": "moyenne_q",
                "return_pct": 12,
                "fees_usdt": 8,
                "turnover": 7,
                "abs_exposure": 0.5,
                "terminated": False,
            }
        )
    results = pd.DataFrame(rows)
    baseline = pd.DataFrame(refs)
    primary = ["01000", "moyenne_q"]
    pairs, summary = comparisons(results, baseline, primary)
    assert len(pairs) == 36
    assert summary.loc[summary.eligible, "reference"].tolist() == ["01000"]
    assert summary.loc[summary.primary, "positive_windows"].item() == 4
    with pytest.raises(ValueError, match="Paires incomplètes"):
        comparisons(results.iloc[:-1], baseline, primary)

"""Tests for configurable epsilon-greedy exploration."""

import numpy as np
import pytest

from src.train import LEARNING_STARTS, epsilon_at


@pytest.mark.parametrize(
    ("decay_steps", "epsilon_min"),
    [
        (40000, 0.05),
        (20000, 0.05),
        (60000, 0.05),
        (40000, 0.01),
        (40000, 0.10),
    ],
)
def test_epsilon_schedule(decay_steps, epsilon_min):
    def schedule(step):
        return epsilon_at(
            step,
            decay_steps=decay_steps,
            epsilon_min=epsilon_min,
        )

    assert schedule(0) == pytest.approx(1.0)
    assert schedule(LEARNING_STARTS) == pytest.approx(1.0)

    midpoint = LEARNING_STARTS + decay_steps // 2

    assert schedule(midpoint) == pytest.approx((1.0 + epsilon_min) / 2)

    endpoint = LEARNING_STARTS + decay_steps

    assert schedule(endpoint) == pytest.approx(epsilon_min)

    assert schedule(endpoint + 10000) == pytest.approx(epsilon_min)

    values = np.array([schedule(step) for step in range(0, 80001, 100)])

    assert np.isfinite(values).all()
    assert (np.diff(values) <= 1e-12).all()
    assert (values >= epsilon_min - 1e-12).all()
    assert (values <= 1.0).all()


def test_default_schedule():
    for step in (0, 1000, 10000, 21000, 41000, 80000):
        expected = 1.0 - 0.95 * min(
            max(0, step - 1000) / 40000,
            1.0,
        )

        assert epsilon_at(step) == pytest.approx(expected)

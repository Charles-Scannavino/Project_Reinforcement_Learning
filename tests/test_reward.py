"""Tests for target-position change penalties."""

import pytest

from src.train import position_change_penalty


@pytest.mark.parametrize(
    ("previous", "current", "coefficient", "expected"),
    [
        (1, 1, 0.001, 0.0),
        (1, 0, 0.001, 0.001),
        (0, 4, 0.001, 0.003),
        (4, 0, 0.001, 0.003),
        (2, 3, 0.001, 0.0005),
        (0, 4, 0.0, 0.0),
        (3, 1, 0.005, 0.005),
    ],
)
def test_position_change_penalty(previous, current, coefficient, expected):
    penalty = position_change_penalty(
        previous,
        current,
        coefficient,
    )

    assert penalty == pytest.approx(expected)
    assert penalty >= 0

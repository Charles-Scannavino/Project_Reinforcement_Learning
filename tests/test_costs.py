"""Tests for exact portfolio cost reconciliation."""

import pytest
from gym_trading_env.utils.portfolio import TargetPortfolio

from src.analyze_costs import account_step


@pytest.mark.parametrize(
    ("old_position", "new_position"),
    [
        (0, 1),
        (1, 0),
        (0, -1),
        (1, 2),
    ],
)
def test_trade_commission(
    old_position,
    new_position,
):
    portfolio = TargetPortfolio(
        position=old_position,
        value=1000,
        price=100,
    )

    result = account_step(
        portfolio,
        old_position,
        new_position,
        100,
        100,
        0.0001,
        0,
    )

    assert result["gross_notional"] > 0
    assert result["commission"] > 0

    assert result["commission"] == pytest.approx(result["gross_notional"] * 0.0001)

    assert result["holding_pnl"] == pytest.approx(0)

    assert result["reconciliation_error"] == (pytest.approx(0, abs=1e-8))


def test_no_trade_holding():
    portfolio = TargetPortfolio(
        position=1,
        value=1000,
        price=100,
    )

    result = account_step(
        portfolio,
        1,
        1,
        100,
        110,
        0.0001,
        0.000003,
    )

    assert result["gross_notional"] == 0
    assert result["commission"] == 0
    assert result["turnover"] == 0

    assert result["holding_pnl"] == (pytest.approx(100))

    assert result["value_after"] == (pytest.approx(1100))


def test_zero_fee_trade():
    portfolio = TargetPortfolio(
        position=0,
        value=1000,
        price=100,
    )

    result = account_step(
        portfolio,
        0,
        1,
        100,
        100,
        0,
        0,
    )

    assert result["gross_notional"] == (pytest.approx(1000))

    assert result["commission"] == (pytest.approx(0))

    assert result["turnover"] == (pytest.approx(1))


def test_interest_replacement_and_repayment():
    portfolio = TargetPortfolio(
        position=-1,
        value=1000,
        price=100,
    )

    first = account_step(
        portfolio,
        -1,
        -1,
        100,
        100,
        0,
        0.000003,
    )

    assert first["interest_effect"] == (pytest.approx(-0.003))

    second = account_step(
        portfolio,
        -1,
        -1,
        100,
        100,
        0,
        0.000003,
    )

    # Interest liabilities are replaced, not accumulated.
    assert second["interest_effect"] == (pytest.approx(0, abs=1e-8))

    assert second["interest_liability_after_update"] == pytest.approx(0.003)

    closing = account_step(
        portfolio,
        -1,
        0,
        100,
        100,
        0.0001,
        0.000003,
    )

    assert closing["interest_repaid_value"] == pytest.approx(0.003)

    assert closing["interest_liability_after_update"] == pytest.approx(0)

    assert closing["reconciliation_error"] == (pytest.approx(0, abs=1e-8))

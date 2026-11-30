"""Reconstruct and reconcile trading costs from frozen-model trajectories.

Replays recorded hourly target positions through ``gym_trading_env``'s exact
``TargetPortfolio`` accounting to decompose portfolio value changes into
holding P&L, proportional trading commissions, and borrow-interest effects.
"""

from __future__ import annotations

import argparse
import logging
from collections.abc import Sequence
from importlib.metadata import version
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from gym_trading_env.utils.portfolio import TargetPortfolio

from src.evaluate_final import FINAL, MODEL_HASH, ROOT
from src.rl_trading.experiments import (
    RESULTS,
    add_output_args,
    atomic_output_dir,
    check_output_target,
    require,
    require_allclose,
    require_array_equal,
    snapshot_hashes,
    verify_hashes,
)
from src.trading_env import (
    BORROW_INTEREST_RATE,
    POSITIONS,
    TRADING_FEES,
)

logger = logging.getLogger(__name__)

EXPECTED_ENV_VERSION: str = "0.3.5"
EXPECTED_EPISODES: int = 10
EXPECTED_STEPS_PER_EPISODE: int = 744
EXPECTED_TRANSITIONS: int = 7430
INITIAL_PORTFOLIO_VALUE: float = 1000.0


def reconcile(actual: Any, expected: Any) -> None:
    """Verify two accounting values match within exact floating-point tolerances.

    Args:
        actual: Reconstructed accounting figure.
        expected: Reference figure from ``gym-trading-env``.
    """
    require_allclose(
        actual,
        expected,
        atol=1e-8,
        rtol=1e-10,
        message="Portfolio accounting reconciliation failed",
    )


def account_step(
    portfolio: TargetPortfolio,
    old_position: float,
    new_position: float,
    price_before: float,
    price_after: float,
    trading_fees: float,
    borrow_interest_rate: float,
) -> dict[str, float]:
    """Apply one hourly ``TargetPortfolio`` transition and decompose its P&L.

    Mirrors ``gym-trading-env==0.3.5`` mechanics verbatim:
    1. If the target position changes, partial or full borrow-interest repayment
       occurs before executing ``trade_to_position``. Buying fees are charged in
       the asset; selling fees are charged in fiat.
    2. Holding P&L accrues on
       ``(asset - interest_asset) * (price_after - price_before)``.
    3. ``update_interest`` replaces (rather than accumulates) borrow liabilities
       in version 0.3.5.

    Args:
        portfolio: Mutable ``TargetPortfolio`` instance mutated in place.
        old_position: Target position prior to this step.
        new_position: Target position chosen for this step.
        price_before: Asset close price at decision time ``t``.
        price_after: Asset close price at next step ``t + 1``.
        trading_fees: Proportional commission rate (e.g. ``0.0001`` for 1 bp).
        borrow_interest_rate: Hourly borrow interest rate applied to margin/short.

    Returns:
        Dictionary containing pre/post valuations, commissions, traded notional,
        turnover, interest effects, holding P&L, net change, and reconciliation error.
    """
    value_before = float(portfolio.valorisation(price_before))
    require(value_before > 0.0, "Non-positive portfolio value")

    commission = 0.0
    notional = 0.0
    repaid_asset = 0.0
    repaid_fiat = 0.0

    if old_position != new_position:
        current_position = float(portfolio.position(price_before))
        ratio = 1.0
        if new_position <= 0 and current_position < 0:
            ratio = min(1.0, new_position / current_position)
        elif new_position >= 1 and current_position > 1:
            ratio = min(1.0, (new_position - 1) / (current_position - 1))

        repaid_asset = (1.0 - ratio) * float(portfolio.interest_asset)
        repaid_fiat = (1.0 - ratio) * float(portfolio.interest_fiat)
        asset_after_repayment = float(portfolio.asset) - repaid_asset

        portfolio.trade_to_position(new_position, price_before, trading_fees)

        value_after_trade = float(portfolio.valorisation(price_before))
        commission = value_before - value_after_trade
        asset_delta = float(portfolio.asset) - asset_after_repayment

        # Buying fees are charged in asset units; selling fees are charged in fiat.
        gross_quantity = (
            asset_delta / (1.0 - trading_fees) if asset_delta > 0 else abs(asset_delta)
        )
        notional = gross_quantity * price_before
        reconcile(commission, notional * trading_fees)

    value_after_trade = float(portfolio.valorisation(price_before))
    value_before_interest = float(portfolio.valorisation(price_after))
    holding_pnl = value_before_interest - value_after_trade
    reconcile(
        holding_pnl,
        (portfolio.asset - portfolio.interest_asset) * (price_after - price_before),
    )

    old_interest_value = float(
        portfolio.interest_asset * price_after + portfolio.interest_fiat
    )
    # gym-trading-env 0.3.5 overwrites interest liabilities each step.
    portfolio.update_interest(borrow_interest_rate)
    new_interest_value = float(
        portfolio.interest_asset * price_after + portfolio.interest_fiat
    )

    value_after = float(portfolio.valorisation(price_after))
    interest_effect = value_after - value_before_interest
    reconcile(interest_effect, old_interest_value - new_interest_value)

    predicted_change = -commission + holding_pnl + interest_effect
    actual_change = value_after - value_before
    reconcile(actual_change, predicted_change)

    return {
        "value_before": value_before,
        "value_after": value_after,
        "commission": commission,
        "gross_notional": notional,
        "turnover": notional / value_before,
        "interest_repaid_asset": repaid_asset,
        "interest_repaid_fiat": repaid_fiat,
        "interest_repaid_value": repaid_asset * price_before + repaid_fiat,
        "interest_liability_before_update": old_interest_value,
        "interest_liability_after_update": new_interest_value,
        "interest_effect": interest_effect,
        "holding_pnl": holding_pnl,
        "net_change": actual_change,
        "reconciliation_error": actual_change - predicted_change,
    }


def _reconstruct_episode(
    episode: int,
    group: pd.DataFrame,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Reconcile all transitions of a single recorded evaluation episode."""
    ordered = group.sort_values("step")
    require_array_equal(
        ordered["step"],
        np.arange(EXPECTED_STEPS_PER_EPISODE),
        message=f"Episode {episode}: unexpected step sequence",
    )

    dates = pd.to_datetime(ordered["date_utc"], utc=True)
    require(
        bool((dates.diff().iloc[1:] == pd.Timedelta(hours=1)).all()),
        f"Episode {episode}: non-hourly chronology",
    )

    first = ordered.iloc[0]
    require(int(first["action"]) == -1, f"Episode {episode}: missing reset row")

    initial_value = float(first["portfolio_value"])
    reconcile(initial_value, INITIAL_PORTFOLIO_VALUE)

    portfolio = TargetPortfolio(
        position=float(first["target_position"]),
        value=initial_value,
        price=float(first["price"]),
    )

    episode_records: list[dict[str, Any]] = []
    for idx in range(1, len(ordered)):
        previous = ordered.iloc[idx - 1]
        current = ordered.iloc[idx]

        action = int(current["action"])
        require(action in range(len(POSITIONS)), f"Invalid action: {action}")
        reconcile(POSITIONS[action], current["target_position"])

        price_before = float(previous["price"])
        price_after = float(current["price"])
        require(price_before > 0 and price_after > 0, "Non-positive price")
        reconcile(portfolio.valorisation(price_before), previous["portfolio_value"])

        cost = account_step(
            portfolio=portfolio,
            old_position=float(previous["target_position"]),
            new_position=float(current["target_position"]),
            price_before=price_before,
            price_after=price_after,
            trading_fees=TRADING_FEES,
            borrow_interest_rate=BORROW_INTEREST_RATE,
        )
        reconcile(cost["value_after"], current["portfolio_value"])
        reconcile(portfolio.real_position(price_after), current["real_position"])
        reconcile(np.log(cost["value_after"] / cost["value_before"]), current["reward"])

        episode_records.append(
            {
                "episode": episode,
                "step": int(current["step"]),
                "date_utc": current["date_utc"],
                "action": action,
                "target_position": current["target_position"],
                "position_changed": bool(
                    previous["target_position"] != current["target_position"]
                ),
                "price_before": price_before,
                "price_after": price_after,
                **cost,
            }
        )

    frame = pd.DataFrame(episode_records)
    final_value = float(frame.iloc[-1]["value_after"])
    fees = float(frame["commission"].sum())
    holding = float(frame["holding_pnl"].sum())
    interest = float(frame["interest_effect"].sum())
    reconcile(final_value - initial_value, holding - fees + interest)

    summary = {
        "episode": episode,
        "initial_value": initial_value,
        "final_value": final_value,
        "net_return": final_value / initial_value - 1.0,
        "commissions": fees,
        "commissions_pct_initial": 100.0 * fees / initial_value,
        "gross_notional": float(frame["gross_notional"].sum()),
        "cumulative_turnover": float(frame["turnover"].sum()),
        "interest_repaid_value": float(frame["interest_repaid_value"].sum()),
        "net_interest_effect": interest,
        "holding_pnl": holding,
        "net_pnl": final_value - initial_value,
        "position_changes": int(frame["position_changed"].sum()),
        "max_reconciliation_error": float(frame["reconciliation_error"].abs().max()),
    }
    return episode_records, summary


def reconstruct_history(
    history: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Reconcile all 10 episodes of a frozen-model ``portfolio_history.csv`` trace.

    Args:
        history: DataFrame loaded from
            ``results/analysis/<period>/portfolio_history.csv``.

    Returns:
        Tuple ``(transaction_history_df, cost_summary_df)``.
    """
    require(
        sorted(history["episode"].unique()) == list(range(1, EXPECTED_EPISODES + 1)),
        "Unexpected episode identifiers in portfolio history",
    )

    records: list[dict[str, Any]] = []
    summaries: list[dict[str, Any]] = []
    for episode, group in history.groupby("episode"):
        episode_records, episode_summary = _reconstruct_episode(int(episode), group)
        records.extend(episode_records)
        summaries.append(episode_summary)

    return pd.DataFrame(records), pd.DataFrame(summaries)


def main(argv: Sequence[str] | None = None) -> Path:
    """Parse CLI arguments and publish reconciled cost tables atomically."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--period",
        choices=["V4", "official"],
        required=True,
        help="Evaluation period whose frozen trajectory should be reconciled.",
    )
    add_output_args(parser)
    args = parser.parse_args(argv)

    require(
        version("gym-trading-env") == EXPECTED_ENV_VERSION,
        f"Expected gym-trading-env=={EXPECTED_ENV_VERSION}",
    )

    source = RESULTS / "analysis" / args.period / "portfolio_history.csv"
    dest_dir = args.output_dir or (RESULTS / "cost_analysis" / args.period)
    check_output_target(dest_dir, overwrite=args.overwrite)

    model = FINAL / "dqn.pt"
    official = ROOT / "eval" / "evaluation_results.csv"
    hashes = snapshot_hashes([source, model, official])
    require(hashes[model] == MODEL_HASH, "Unexpected official model SHA-256 hash")

    history = pd.read_csv(source)
    transactions, summary = reconstruct_history(history)
    require(
        len(transactions) == EXPECTED_TRANSITIONS,
        f"Expected {EXPECTED_TRANSITIONS} transitions, got {len(transactions)}",
    )
    require(
        len(summary) == EXPECTED_EPISODES,
        f"Expected {EXPECTED_EPISODES} episode summaries, got {len(summary)}",
    )
    require(
        bool(
            np.isfinite(transactions.select_dtypes(include="number").to_numpy()).all()
        ),
        "Non-finite accounting result",
    )

    with atomic_output_dir(dest_dir, overwrite=args.overwrite) as staging:
        transactions.to_csv(staging / "transaction_history.csv", index=False)
        summary.to_csv(staging / "cost_summary.csv", index=False)
        verify_hashes(hashes)

    logger.info("Cost reconciliation complete: %s", dest_dir)
    print("\n===== COST SUMMARY =====")
    print(summary.to_string(index=False))
    print("\n===== MEAN COST METRICS =====")
    print(summary.drop(columns=["episode"]).mean().to_string())
    print("\nCOST RECONCILIATION OK")
    print("OFFICIAL ARTIFACTS UNCHANGED")
    print("Output:", dest_dir)
    return dest_dir


if __name__ == "__main__":
    main()

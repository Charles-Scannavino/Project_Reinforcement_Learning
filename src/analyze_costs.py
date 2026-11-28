"""Reconstruct trading costs from frozen-model trajectories."""

import argparse
import hashlib
import tempfile
from importlib.metadata import version
from pathlib import Path

import numpy as np
import pandas as pd
from gym_trading_env.utils.portfolio import TargetPortfolio

from src.evaluate_final import FINAL, MODEL_HASH, ROOT
from src.trading_env import (
    BORROW_INTEREST_RATE,
    POSITIONS,
    TRADING_FEES,
)


def reconcile(actual, expected):
    np.testing.assert_allclose(
        actual,
        expected,
        atol=1e-8,
        rtol=1e-10,
    )


def account_step(
    portfolio,
    old_position,
    new_position,
    price_before,
    price_after,
    trading_fees,
    borrow_interest_rate,
):
    """Apply the original portfolio operations and measure their effects."""
    value_before = portfolio.valorisation(price_before)

    if value_before <= 0:
        raise ValueError("Non-positive portfolio value")

    commission = 0.0
    notional = 0.0
    repaid_asset = 0.0
    repaid_fiat = 0.0

    if old_position != new_position:
        # Reconstruct the interest repayment preceding the trade.
        current_position = portfolio.position(price_before)

        ratio = 1.0

        if new_position <= 0 and current_position < 0:
            ratio = min(
                1.0,
                new_position / current_position,
            )

        elif new_position >= 1 and current_position > 1:
            ratio = min(
                1.0,
                (new_position - 1) / (current_position - 1),
            )

        repaid_asset = (1 - ratio) * portfolio.interest_asset

        repaid_fiat = (1 - ratio) * portfolio.interest_fiat

        asset_after_repayment = portfolio.asset - repaid_asset

        # Execute the genuine library implementation.
        portfolio.trade_to_position(
            new_position,
            price_before,
            trading_fees,
        )

        value_after_trade = portfolio.valorisation(price_before)

        commission = value_before - value_after_trade

        asset_delta = portfolio.asset - asset_after_repayment

        # Buying fees are charged in the asset.
        # Selling fees are charged in fiat.
        gross_quantity = (
            asset_delta / (1 - trading_fees) if asset_delta > 0 else abs(asset_delta)
        )

        notional = gross_quantity * price_before

        reconcile(
            commission,
            notional * trading_fees,
        )

    value_after_trade = portfolio.valorisation(price_before)

    value_before_interest = portfolio.valorisation(price_after)

    holding_pnl = value_before_interest - value_after_trade

    reconcile(
        holding_pnl,
        (portfolio.asset - portfolio.interest_asset) * (price_after - price_before),
    )

    old_interest_value = (
        portfolio.interest_asset * price_after + portfolio.interest_fiat
    )

    # Version 0.3.5 replaces the interest liabilities.
    portfolio.update_interest(borrow_interest_rate)

    new_interest_value = (
        portfolio.interest_asset * price_after + portfolio.interest_fiat
    )

    value_after = portfolio.valorisation(price_after)

    interest_effect = value_after - value_before_interest

    reconcile(
        interest_effect,
        old_interest_value - new_interest_value,
    )

    predicted_change = -commission + holding_pnl + interest_effect

    actual_change = value_after - value_before

    reconcile(
        actual_change,
        predicted_change,
    )

    return {
        "value_before": value_before,
        "value_after": value_after,
        "commission": commission,
        "gross_notional": notional,
        "turnover": notional / value_before,
        "interest_repaid_asset": repaid_asset,
        "interest_repaid_fiat": repaid_fiat,
        "interest_repaid_value": (repaid_asset * price_before + repaid_fiat),
        "interest_liability_before_update": (old_interest_value),
        "interest_liability_after_update": (new_interest_value),
        "interest_effect": interest_effect,
        "holding_pnl": holding_pnl,
        "net_change": actual_change,
        "reconciliation_error": (actual_change - predicted_change),
    }


def reconstruct_history(history):
    records = []
    summaries = []

    if sorted(history["episode"].unique()) != list(range(1, 11)):
        raise ValueError("Unexpected episodes")

    for episode, group in history.groupby("episode"):
        group = group.sort_values("step")

        np.testing.assert_array_equal(
            group["step"],
            np.arange(744),
        )

        dates = pd.to_datetime(
            group["date_utc"],
            utc=True,
        )

        if not (dates.diff().iloc[1:] == pd.Timedelta(hours=1)).all():
            raise ValueError("Unexpected chronology")

        first = group.iloc[0]

        if first["action"] != -1:
            raise ValueError("Missing reset observation")

        initial_value = float(first["portfolio_value"])

        reconcile(initial_value, 1000.0)

        portfolio = TargetPortfolio(
            position=float(first["target_position"]),
            value=initial_value,
            price=float(first["price"]),
        )

        episode_records = []

        for i in range(1, len(group)):
            previous = group.iloc[i - 1]
            current = group.iloc[i]

            action = int(current["action"])

            if action not in range(len(POSITIONS)):
                raise ValueError("Invalid action")

            reconcile(
                POSITIONS[action],
                current["target_position"],
            )

            price_before = float(previous["price"])
            price_after = float(current["price"])

            if price_before <= 0 or price_after <= 0:
                raise ValueError("Invalid price")

            reconcile(
                portfolio.valorisation(price_before),
                previous["portfolio_value"],
            )

            cost = account_step(
                portfolio=portfolio,
                old_position=float(previous["target_position"]),
                new_position=float(current["target_position"]),
                price_before=price_before,
                price_after=price_after,
                trading_fees=TRADING_FEES,
                borrow_interest_rate=BORROW_INTEREST_RATE,
            )

            # Verify every reconstructed historical transition.
            reconcile(
                cost["value_after"],
                current["portfolio_value"],
            )

            reconcile(
                portfolio.real_position(price_after),
                current["real_position"],
            )

            reconcile(
                np.log(cost["value_after"] / cost["value_before"]),
                current["reward"],
            )

            record = {
                "episode": int(episode),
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

            episode_records.append(record)

        frame = pd.DataFrame(episode_records)

        final_value = frame.iloc[-1]["value_after"]

        fees = frame["commission"].sum()
        holding = frame["holding_pnl"].sum()
        interest = frame["interest_effect"].sum()

        reconcile(
            final_value - initial_value,
            holding - fees + interest,
        )

        summaries.append(
            {
                "episode": int(episode),
                "initial_value": initial_value,
                "final_value": final_value,
                "net_return": (final_value / initial_value - 1),
                "commissions": fees,
                "commissions_pct_initial": (100 * fees / initial_value),
                "gross_notional": frame["gross_notional"].sum(),
                "cumulative_turnover": frame["turnover"].sum(),
                "interest_repaid_value": frame["interest_repaid_value"].sum(),
                "net_interest_effect": interest,
                "holding_pnl": holding,
                "net_pnl": final_value - initial_value,
                "position_changes": frame["position_changed"].sum(),
                "max_reconciliation_error": frame["reconciliation_error"].abs().max(),
            }
        )

        records.extend(episode_records)

    return (
        pd.DataFrame(records),
        pd.DataFrame(summaries),
    )


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--period",
        choices=["V4", "official"],
        required=True,
    )
    args = parser.parse_args(argv)

    if version("gym-trading-env") != "0.3.5":
        raise ValueError("Unexpected library version")

    source = ROOT / "results" / "analysis" / args.period / "portfolio_history.csv"

    output = ROOT / "results" / "cost_analysis" / args.period

    if output.exists():
        raise FileExistsError(output)

    model = FINAL / "dqn.pt"
    official = ROOT / "eval" / "evaluation_results.csv"

    protected = [source, model, official]

    hashes = {path: hashlib.sha256(path.read_bytes()).hexdigest() for path in protected}

    if hashes[model] != MODEL_HASH:
        raise ValueError("Unexpected model hash")

    history = pd.read_csv(source)

    transactions, summary = reconstruct_history(history)

    if len(transactions) != 7430:
        raise ValueError("Unexpected transaction history")

    if len(summary) != 10:
        raise ValueError("Unexpected summary size")

    if not np.isfinite(transactions.select_dtypes(include="number").to_numpy()).all():
        raise ValueError("Non-finite accounting result")

    output.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        dest = Path(tmp) / "diagnostics"
        dest.mkdir()

        transactions.to_csv(
            dest / "transaction_history.csv",
            index=False,
        )

        summary.to_csv(
            dest / "cost_summary.csv",
            index=False,
        )

        for path, digest in hashes.items():
            current_hash = hashlib.sha256(path.read_bytes()).hexdigest()

            if current_hash != digest:
                raise RuntimeError(f"Protected file changed: {path}")

        if output.exists():
            raise FileExistsError(output)

        dest.rename(output)

    print("\n===== COST SUMMARY =====")

    print(summary.to_string(index=False))

    print("\n===== MEAN COST METRICS =====")

    print(summary.drop(columns=["episode"]).mean().to_string())

    print("\nCOST RECONCILIATION OK")
    print("OFFICIAL ARTIFACTS UNCHANGED")
    print("Output:", output)


if __name__ == "__main__":
    main()

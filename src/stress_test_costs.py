"""Run realistic multi-tier transaction cost, borrow-interest, and funding stress tests.

Replays recorded transaction histories across configurable fee tiers (default
1, 5, 10, 15 bps), execution slippage, corrected cumulative borrow interest
(fixing ``gym-trading-env==0.3.5`` liability overwriting), and crypto perpetual
funding (default 0.01% / 8h). Never modifies frozen academic artifacts.
"""

from __future__ import annotations

import argparse
import logging
from collections.abc import Sequence
from pathlib import Path

import pandas as pd

from src.rl_trading.config import RESULTS
from src.rl_trading.io import atomic_output_dir, require
from src.rl_trading.stress_test import (
    DEFAULT_FEE_TIERS_BPS,
    DEFAULT_PERP_FUNDING_8H,
    default_stress_scenarios,
    stress_test_history,
    summarize_stress_results,
)

LOGGER = logging.getLogger(__name__)
DEFAULT_HISTORY_PATH = RESULTS / "per_diagnostics" / "transaction_history.csv"


def _parse_fee_tiers(raw: str) -> list[float]:
    """Parse a comma-separated list of non-negative fee tiers in basis points."""
    try:
        tiers = [float(token.strip()) for token in raw.split(",") if token.strip()]
    except ValueError as exc:
        raise ValueError(f"Invalid --fee-tiers specification: {raw!r}") from exc
    require(len(tiers) >= 1, "--fee-tiers must contain at least one value")
    require(all(t >= 0.0 for t in tiers), "Fee tiers must be non-negative")
    return tiers


def build_parser() -> argparse.ArgumentParser:
    """Build the CLI argument parser for the realistic cost stress-test runner."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--history",
        type=Path,
        default=DEFAULT_HISTORY_PATH,
        help=(
            "Path to a recorded transaction_history.csv or episode_history.csv file "
            f"(default: {DEFAULT_HISTORY_PATH})."
        ),
    )
    parser.add_argument(
        "--run",
        default=None,
        help="Optional single run identifier filter when history has a 'run' column.",
    )
    parser.add_argument(
        "--experiment",
        default=None,
        help="Optional experiment filter (e.g., E5d) when history has 'experiment'.",
    )
    parser.add_argument(
        "--fee-tiers",
        default=",".join(f"{tier:g}" for tier in DEFAULT_FEE_TIERS_BPS),
        help="Comma-separated commission tiers in bps (default: '1,5,10,15').",
    )
    parser.add_argument(
        "--slippage-bps",
        type=float,
        default=0.0,
        help="Adverse execution slippage per trade in bps (default: 0.0).",
    )
    parser.add_argument(
        "--funding-rate-8h",
        type=float,
        default=DEFAULT_PERP_FUNDING_8H,
        help=(
            "Perpetual funding rate charged every 8 hours as a decimal fraction "
            f"(default: {DEFAULT_PERP_FUNDING_8H}, i.e., 0.01%% / 8h)."
        ),
    )
    parser.add_argument(
        "--funding-mode",
        choices=["signed", "adverse"],
        default="signed",
        help=(
            "Funding sign convention: 'signed' (longs pay positive rate, shorts "
            "receive) or 'adverse' (all directional exposure pays) (default: signed)."
        ),
    )
    parser.add_argument(
        "--use-next-open",
        action="store_true",
        help="Execute trades at open[t+1] when an 'open_next' column is present.",
    )
    parser.add_argument(
        "--no-gym-baseline",
        action="store_true",
        help="Omit the unpatched gym-trading-env 0.3.5 overwrite baseline scenario.",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=None,
        help=(
            "Optional directory where stress_test_runs.csv and "
            "stress_test_summary.csv are saved atomically."
        ),
    )
    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Allow replacing an existing --output-dir.",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> pd.DataFrame:
    """Execute the cost stress test and optionally export CSV tables."""
    if not logging.getLogger().handlers:
        logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")

    args = build_parser().parse_args(argv)
    require(args.history.is_file(), f"History CSV not found: {args.history}")

    history = pd.read_csv(args.history)
    if args.run is not None:
        require("run" in history.columns, "--run filter requires a 'run' column")
        history = history.loc[history["run"] == args.run].copy()
    if args.experiment is not None:
        require(
            "experiment" in history.columns,
            "--experiment filter requires an 'experiment' column",
        )
        history = history.loc[history["experiment"] == args.experiment].copy()
    require(not history.empty, "No rows left in history after filtering")

    scenarios = default_stress_scenarios(
        fee_tiers_bps=_parse_fee_tiers(args.fee_tiers),
        slippage_bps=args.slippage_bps,
        funding_rate_8h=args.funding_rate_8h,
        funding_mode=args.funding_mode,
        use_next_open=args.use_next_open,
        include_gym_baseline=not args.no_gym_baseline,
    )

    runs_df = stress_test_history(history, scenarios=scenarios)
    summary_df = summarize_stress_results(runs_df)

    print("\n===== REALISTIC COST STRESS TEST SUMMARY =====")
    print(summary_df.to_string(index=False))

    if args.output_dir is not None:
        with atomic_output_dir(args.output_dir, overwrite=args.overwrite) as staging:
            runs_df.to_csv(staging / "stress_test_runs.csv", index=False)
            summary_df.to_csv(staging / "stress_test_summary.csv", index=False)
        LOGGER.info("Stress-test CSV outputs written to %s", args.output_dir)

    return summary_df


if __name__ == "__main__":
    main()

"""Realistic financial cost stress-testing separate from the frozen course evaluator.

Models three market frictions absent from or bugged in ``gym-trading-env==0.3.5``:

1. **Cumulative borrow interest (``+=``)**: fixes ``Portfolio.update_interest`` in
   ``gym-trading-env==0.3.5``, which overwrites (``=``) rather than accumulates
   borrowed asset/fiat interest across consecutive holding hours.
2. **Tiered commissions and execution slippage**: replays trajectories across
   configurable taker/maker fee schedules (e.g., 1, 5, 10, 15 bps), bps slippage,
   and optional next-bar ``open[t+1]`` execution prices.
3. **Crypto perpetual funding**: models periodic 8-hour funding transfers (e.g.,
   ``0.01% / 8h``) on open directional notional exposure.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

import numpy as np
import pandas as pd

from src.rl_trading.config import BORROW_INTEREST_RATE, POSITIONS
from src.rl_trading.io import require
from src.rl_trading.stats import (
    annualized_sharpe,
    annualized_sortino,
    calmar_ratio,
    max_drawdown,
)

DEFAULT_FEE_TIERS_BPS: tuple[float, ...] = (1.0, 5.0, 10.0, 15.0)
DEFAULT_PERP_FUNDING_8H: float = 0.0001  # 0.01% per 8 hours (~10.95% APR)
FUNDING_INTERVAL_HOURS: int = 8


@dataclass(frozen=True)
class StressScenario:
    """Configuration for a single financial friction replay scenario.

    Attributes:
        name: Human-readable scenario identifier for tables and CSV exports.
        fee_bps: Proportional commission per trade in basis points (1 bps = 1e-4).
        slippage_bps: Adverse execution slippage per trade in basis points.
        use_next_open: Execute rebalances at ``open[t+1]`` when available instead
            of ``close[t]``.
        cumulative_borrow_interest: Accumulate borrow interest (``+=``) across
            holding hours when ``True``; reproduce ``gym-trading-env 0.3.5``
            overwrite behavior (``=``) when ``False``.
        borrow_interest_rate: Hourly borrow rate on negative asset/fiat balances.
        funding_rate_8h: Crypto perpetual funding rate applied every 8 hours
            (e.g., ``0.0001`` = ``0.01% / 8h``).
        funding_mode: ``"signed"`` (longs pay positive funding, shorts receive) or
            ``"adverse"`` (all directional exposure pays conservative funding drag).
    """

    name: str
    fee_bps: float = 1.0
    slippage_bps: float = 0.0
    use_next_open: bool = False
    cumulative_borrow_interest: bool = True
    borrow_interest_rate: float = BORROW_INTEREST_RATE
    funding_rate_8h: float = 0.0
    funding_mode: str = "signed"

    def __post_init__(self) -> None:
        require(np.isfinite(self.fee_bps) and self.fee_bps >= 0.0, "Invalid fee_bps")
        require(
            np.isfinite(self.slippage_bps) and self.slippage_bps >= 0.0,
            "Invalid slippage_bps",
        )
        require(
            (self.fee_bps + self.slippage_bps) * 1e-4 < 0.5,
            "Combined fee and slippage must be < 50%",
        )
        require(
            np.isfinite(self.borrow_interest_rate) and self.borrow_interest_rate >= 0.0,
            "Invalid borrow_interest_rate",
        )
        require(np.isfinite(self.funding_rate_8h), "Invalid funding_rate_8h")
        require(
            self.funding_mode in ("signed", "adverse"),
            f"Unsupported funding_mode: {self.funding_mode}",
        )

    @property
    def fee_rate(self) -> float:
        """Fractional commission rate corresponding to ``fee_bps``."""
        return self.fee_bps * 1e-4

    @property
    def slippage_rate(self) -> float:
        """Fractional adverse slippage rate corresponding to ``slippage_bps``."""
        return self.slippage_bps * 1e-4


def default_stress_scenarios(
    fee_tiers_bps: Sequence[float] = DEFAULT_FEE_TIERS_BPS,
    *,
    slippage_bps: float = 0.0,
    funding_rate_8h: float = DEFAULT_PERP_FUNDING_8H,
    funding_mode: str = "signed",
    use_next_open: bool = False,
    include_gym_baseline: bool = True,
) -> list[StressScenario]:
    """Build a standard stress-test ladder comparing gym baseline vs realistic tiers."""
    scenarios: list[StressScenario] = []
    if include_gym_baseline:
        scenarios.append(
            StressScenario(
                name="gym_0.3.5_baseline_1bps",
                fee_bps=1.0,
                slippage_bps=0.0,
                use_next_open=False,
                cumulative_borrow_interest=False,
                borrow_interest_rate=BORROW_INTEREST_RATE,
                funding_rate_8h=0.0,
                funding_mode=funding_mode,
            )
        )

    for fee_bps in fee_tiers_bps:
        tag = f"{fee_bps:g}bps"
        if slippage_bps > 0:
            tag += f"_slip{slippage_bps:g}bps"
        if use_next_open:
            tag += "_next_open"
        if funding_rate_8h != 0.0:
            tag += f"_fund{funding_rate_8h * 1e4:g}bps8h"
        scenarios.append(
            StressScenario(
                name=f"realistic_{tag}",
                fee_bps=float(fee_bps),
                slippage_bps=float(slippage_bps),
                use_next_open=use_next_open,
                cumulative_borrow_interest=True,
                borrow_interest_rate=BORROW_INTEREST_RATE,
                funding_rate_8h=float(funding_rate_8h),
                funding_mode=funding_mode,
            )
        )
    return scenarios


class RealisticPortfolio:
    """Margin-capable portfolio accounting engine with cumulative borrow interest."""

    def __init__(
        self,
        asset: float,
        fiat: float,
        interest_asset: float = 0.0,
        interest_fiat: float = 0.0,
    ) -> None:
        self.asset = float(asset)
        self.fiat = float(fiat)
        self.interest_asset = float(interest_asset)
        self.interest_fiat = float(interest_fiat)

    @classmethod
    def from_target(
        cls,
        position: float,
        value: float,
        price: float,
    ) -> RealisticPortfolio:
        """Create a portfolio initialized at ``position`` with net equity ``value``."""
        require(value > 0.0 and np.isfinite(value), "Initial value must be positive")
        require(price > 0.0 and np.isfinite(price), "Initial price must be positive")
        return cls(
            asset=position * value / price,
            fiat=(1.0 - position) * value,
        )

    def valorisation(self, price: float) -> float:
        """Net mark-to-market equity after deducting accrued borrow liabilities."""
        return (
            self.asset * price
            + self.fiat
            - self.interest_asset * price
            - self.interest_fiat
        )

    def position(self, price: float) -> float:
        """Gross asset exposure relative to current net equity."""
        val = self.valorisation(price)
        return (self.asset * price / val) if val > 0.0 else 0.0

    def real_position(self, price: float) -> float:
        """Net asset exposure (asset minus borrowed interest) relative to equity."""
        val = self.valorisation(price)
        return ((self.asset - self.interest_asset) * price / val) if val > 0.0 else 0.0

    def _repay_interest(
        self,
        target_position: float,
        price: float,
        *,
        repay_on_flip: bool,
    ) -> float:
        """Repay accrued borrow interest when deleveraging or flipping exposure."""
        current_pos = self.position(price)
        ratio = 1.0

        if current_pos < 0.0:
            if target_position <= 0.0:
                ratio = min(1.0, target_position / current_pos)
            elif repay_on_flip:
                ratio = 0.0
        elif current_pos > 1.0:
            if target_position >= 1.0:
                ratio = min(1.0, (target_position - 1.0) / (current_pos - 1.0))
            elif repay_on_flip:
                ratio = 0.0

        if ratio >= 1.0:
            return 0.0

        repaid_asset = (1.0 - ratio) * self.interest_asset
        repaid_fiat = (1.0 - ratio) * self.interest_fiat
        self.asset -= repaid_asset
        self.fiat -= repaid_fiat
        self.interest_asset *= ratio
        self.interest_fiat *= ratio
        return repaid_asset * price + repaid_fiat

    def trade_to_position(
        self,
        target_position: float,
        price: float,
        fee_rate: float,
        slippage_rate: float = 0.0,
        *,
        repay_on_flip: bool = True,
    ) -> dict[str, float]:
        """Rebalance to ``target_position`` at ``price`` charging fees and slippage."""
        val_before = self.valorisation(price)
        if val_before <= 0.0:
            return {
                "gross_notional": 0.0,
                "commission": 0.0,
                "slippage": 0.0,
                "turnover": 0.0,
                "interest_repaid": 0.0,
            }

        repaid_value = self._repay_interest(
            target_position,
            price,
            repay_on_flip=repay_on_flip,
        )

        val_now = self.valorisation(price)
        if val_now <= 0.0:
            return {
                "gross_notional": 0.0,
                "commission": 0.0,
                "slippage": 0.0,
                "turnover": 0.0,
                "interest_repaid": repaid_value,
            }

        eff_cost = fee_rate + slippage_rate
        raw_delta = target_position * val_now / price - self.asset
        if raw_delta > 0.0:
            asset_trade = raw_delta / (1.0 - eff_cost + eff_cost * target_position)
            self.asset += asset_trade * (1.0 - eff_cost)
            self.fiat -= asset_trade * price
            gross_notional = asset_trade * price
        elif raw_delta < 0.0:
            asset_trade = raw_delta / (1.0 - eff_cost * target_position)
            self.asset += asset_trade
            self.fiat += (-asset_trade * price) * (1.0 - eff_cost)
            gross_notional = abs(asset_trade) * price
        else:
            gross_notional = 0.0

        return {
            "gross_notional": gross_notional,
            "commission": gross_notional * fee_rate,
            "slippage": gross_notional * slippage_rate,
            "turnover": gross_notional / val_before,
            "interest_repaid": repaid_value,
        }

    def update_interest(
        self,
        borrow_interest_rate: float,
        price: float,
        *,
        cumulative: bool = True,
    ) -> float:
        """Update borrowed asset/fiat interest liabilities and return equity drag.

        When ``cumulative=True`` (realistic accounting), new hourly interest is
        added (``+=``) to unpaid liabilities. When ``cumulative=False``, liabilities
        are replaced (``=``), matching ``gym-trading-env==0.3.5``.
        """
        val_before = self.valorisation(price)
        accrued_asset = max(0.0, -self.asset) * borrow_interest_rate
        accrued_fiat = max(0.0, -self.fiat) * borrow_interest_rate
        if cumulative:
            self.interest_asset += accrued_asset
            self.interest_fiat += accrued_fiat
        else:
            self.interest_asset = accrued_asset
            self.interest_fiat = accrued_fiat
        val_after = self.valorisation(price)
        return val_before - val_after

    def apply_funding(
        self,
        price: float,
        funding_rate: float,
        *,
        mode: str = "signed",
    ) -> float:
        """Deduct periodic perpetual funding transfer and return net cost paid."""
        if funding_rate == 0.0:
            return 0.0
        notional = (self.asset - self.interest_asset) * price
        payment = (
            abs(notional) * funding_rate
            if mode == "adverse"
            else notional * funding_rate
        )
        self.fiat -= payment
        return payment


def replay_trajectory(
    prices_before: Sequence[float] | np.ndarray,
    prices_after: Sequence[float] | np.ndarray,
    target_positions: Sequence[float] | np.ndarray,
    scenario: StressScenario,
    *,
    initial_position: float = 0.0,
    initial_value: float = 1000.0,
    exec_prices: Sequence[float] | np.ndarray | None = None,
) -> dict[str, Any]:
    """Replay a fixed target-position trajectory under a realistic friction scenario.

    Args:
        prices_before: Bar-start mark prices ``close[t]`` of shape ``(T,)``.
        prices_after: Bar-end mark prices ``close[t+1]`` of shape ``(T,)``.
        target_positions: Desired target exposures ``p_t`` chosen at each step ``(T,)``.
        scenario: Friction parameters defining commissions, slippage, borrow accrual,
            and perpetual funding.
        initial_position: Starting exposure at ``t = 0`` before step 1.
        initial_value: Starting portfolio equity (default ``1000.0``).
        exec_prices: Optional next-bar execution prices ``open[t+1]`` of shape ``(T,)``
            used when ``scenario.use_next_open`` is ``True``.

    Returns:
        Dictionary of exact return, friction breakdown, turnover, and risk metrics.
    """
    p_before = np.asarray(prices_before, dtype=np.float64)
    p_after = np.asarray(prices_after, dtype=np.float64)
    targets = np.asarray(target_positions, dtype=np.float64)
    n_steps = len(targets)

    require(n_steps >= 1, "Trajectory must contain at least one step")
    require(
        p_before.shape == (n_steps,) and p_after.shape == (n_steps,),
        "Price arrays must match target_positions length",
    )
    require(
        bool(
            np.isfinite(p_before).all()
            and np.isfinite(p_after).all()
            and np.isfinite(targets).all()
        ),
        "Trajectory contains non-finite values",
    )
    require(
        bool((p_before > 0.0).all() and (p_after > 0.0).all()),
        "Prices must be strictly positive",
    )

    fill_prices = p_before
    if scenario.use_next_open and exec_prices is not None:
        fill_prices = np.asarray(exec_prices, dtype=np.float64)
        require(fill_prices.shape == (n_steps,), "exec_prices length mismatch")
        require(
            bool(np.isfinite(fill_prices).all() and (fill_prices > 0.0).all()),
            "exec_prices must be finite and strictly positive",
        )

    portfolio = RealisticPortfolio.from_target(
        position=initial_position,
        value=initial_value,
        price=float(p_before[0]),
    )

    valuations = np.empty(n_steps + 1, dtype=np.float64)
    valuations[0] = initial_value
    prev_target = float(initial_position)

    total_commission = 0.0
    total_slippage = 0.0
    total_interest_cost = 0.0
    total_funding_cost = 0.0
    total_turnover = 0.0
    trades = 0
    liquidated = False
    completed_steps = 0

    for t in range(n_steps):
        new_target = float(targets[t])
        trade_price = float(fill_prices[t])
        mark_price = float(p_after[t])

        if new_target != prev_target:
            trade_stats = portfolio.trade_to_position(
                target_position=new_target,
                price=trade_price,
                fee_rate=scenario.fee_rate,
                slippage_rate=scenario.slippage_rate,
                repay_on_flip=scenario.cumulative_borrow_interest,
            )
            total_commission += trade_stats["commission"]
            total_slippage += trade_stats["slippage"]
            total_turnover += trade_stats["turnover"]
            trades += 1
            prev_target = new_target

        interest_drag = portfolio.update_interest(
            scenario.borrow_interest_rate,
            mark_price,
            cumulative=scenario.cumulative_borrow_interest,
        )
        total_interest_cost += interest_drag

        if (t + 1) % FUNDING_INTERVAL_HOURS == 0 and scenario.funding_rate_8h != 0.0:
            total_funding_cost += portfolio.apply_funding(
                mark_price,
                scenario.funding_rate_8h,
                mode=scenario.funding_mode,
            )

        end_val = portfolio.valorisation(mark_price)
        completed_steps = t + 1
        if end_val <= 0.0:
            valuations[t + 1] = 0.0
            liquidated = True
            break
        valuations[t + 1] = end_val

    curve = valuations[: completed_steps + 1]
    final_value = float(curve[-1])
    portfolio_return = final_value / initial_value - 1.0
    market_return = float(p_after[completed_steps - 1] / p_before[0] - 1.0)

    if liquidated or len(curve) < 3:
        sharpe = float("nan")
        sortino = float("nan")
        mdd = 1.0 if liquidated else float("nan")
        calmar = float("nan")
    else:
        hourly_returns = np.diff(curve) / curve[:-1]
        sharpe = annualized_sharpe(hourly_returns)
        sortino = annualized_sortino(hourly_returns)
        mdd = max_drawdown(curve)
        calmar = calmar_ratio(curve)

    total_friction = (
        total_commission + total_slippage + total_interest_cost + total_funding_cost
    )
    return {
        "scenario": scenario.name,
        "fee_bps": scenario.fee_bps,
        "slippage_bps": scenario.slippage_bps,
        "use_next_open": scenario.use_next_open,
        "cumulative_borrow": scenario.cumulative_borrow_interest,
        "funding_rate_8h": scenario.funding_rate_8h,
        "steps": completed_steps,
        "trades": trades,
        "liquidated": liquidated,
        "initial_value": initial_value,
        "final_value": final_value,
        "portfolio_return": portfolio_return,
        "market_return": market_return,
        "excess_return": portfolio_return - market_return,
        "total_commission": total_commission,
        "total_slippage": total_slippage,
        "total_interest_cost": total_interest_cost,
        "total_funding_cost": total_funding_cost,
        "total_friction_cost": total_friction,
        "total_friction_pct": total_friction / initial_value,
        "total_turnover": total_turnover,
        "annualized_sharpe": sharpe,
        "annualized_sortino": sortino,
        "max_drawdown": mdd,
        "calmar_ratio": calmar,
    }


def _extract_group_trajectory(
    group: pd.DataFrame,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, float, np.ndarray | None]:
    """Normalize either diagnostic transaction history or episode history schemas."""
    ordered = group.sort_values("step")
    if {"price_before", "price_after", "target_position"}.issubset(ordered.columns):
        p_before = ordered["price_before"].to_numpy(dtype=np.float64)
        p_after = ordered["price_after"].to_numpy(dtype=np.float64)
        targets = ordered["target_position"].to_numpy(dtype=np.float64)
        init_pos = (
            float(ordered["real_position_before"].iloc[0])
            if "real_position_before" in ordered.columns
            else 0.0
        )
        exec_prices = (
            ordered["open_next"].to_numpy(dtype=np.float64)
            if "open_next" in ordered.columns
            else None
        )
        return p_before, p_after, targets, init_pos, exec_prices

    if {"price", "target_position"}.issubset(ordered.columns):
        require(len(ordered) >= 2, "Episode history needs reset row plus >= 1 step")
        prices = ordered["price"].to_numpy(dtype=np.float64)
        p_before = prices[:-1]
        p_after = prices[1:]
        targets = ordered["target_position"].iloc[1:].to_numpy(dtype=np.float64)
        init_pos = float(ordered["target_position"].iloc[0])
        exec_prices = (
            ordered["open"].iloc[1:].to_numpy(dtype=np.float64)
            if "open" in ordered.columns
            else None
        )
        return p_before, p_after, targets, init_pos, exec_prices

    raise ValueError(
        "History DataFrame must contain either (price_before, price_after, "
        "target_position) or (price, target_position)"
    )


def stress_test_history(
    history: pd.DataFrame,
    scenarios: Sequence[StressScenario] | None = None,
    *,
    initial_value: float = 1000.0,
) -> pd.DataFrame:
    """Replay one or more recorded transaction histories across stress scenarios.

    Automatically groups by ``run`` (diagnostic histories) or ``episode``
    (evaluation histories) when those columns are present.

    Args:
        history: Transaction or episode history DataFrame.
        scenarios: Scenarios to evaluate; defaults to :func:`default_stress_scenarios`.
        initial_value: Starting equity per run/episode.

    Returns:
        DataFrame with one row per ``(group, scenario)``.
    """
    active_scenarios = (
        default_stress_scenarios() if scenarios is None else list(scenarios)
    )
    require(len(active_scenarios) >= 1, "At least one StressScenario is required")

    if "run" in history.columns:
        group_col = "run"
    elif "episode" in history.columns:
        group_col = "episode"
    else:
        group_col = None

    groups: list[tuple[str, pd.DataFrame]] = (
        [(str(name), grp) for name, grp in history.groupby(group_col, sort=False)]
        if group_col is not None
        else [("trajectory", history)]
    )

    rows: list[dict[str, Any]] = []
    for label, group in groups:
        p_before, p_after, targets, init_pos, exec_prices = _extract_group_trajectory(
            group
        )
        meta: dict[str, Any] = {group_col or "trajectory": label}
        for col in ("window", "experiment", "seed"):
            if col in group.columns:
                meta[col] = group[col].iloc[0]

        for scenario in active_scenarios:
            metrics = replay_trajectory(
                p_before,
                p_after,
                targets,
                scenario,
                initial_position=init_pos,
                initial_value=initial_value,
                exec_prices=exec_prices,
            )
            rows.append({**meta, **metrics})

    return pd.DataFrame(rows)


def stress_test_agent(
    agent: Any,
    frame: pd.DataFrame,
    scenarios: Sequence[StressScenario] | None = None,
    *,
    positions: Sequence[float] | None = None,
    initial_position: float = 0.0,
    initial_value: float = 1000.0,
) -> pd.DataFrame:
    """Roll out a greedy agent on an OHLCV+features frame and replay under frictions.

    Captures the agent's action sequence on the standard ``TradingEnv`` observation
    stream and replays the resulting target exposures across every scenario,
    supplying ``frame["open"].iloc[1:]`` as next-bar execution prices when
    ``scenario.use_next_open`` is enabled.

    Args:
        agent: Policy implementing ``choose_action_eval(state) -> int``.
        frame: Chronological DataFrame containing OHLCV and ``feature_*`` columns.
        scenarios: Stress scenarios; defaults to :func:`default_stress_scenarios`.
        positions: Action space target positions; defaults to :data:`POSITIONS`.
        initial_position: Initial portfolio exposure.
        initial_value: Starting equity.

    Returns:
        DataFrame with one row per stress scenario.
    """
    import gym_trading_env  # noqa: F401
    import gymnasium as gym

    active_positions = list(POSITIONS if positions is None else positions)
    active_scenarios = (
        default_stress_scenarios() if scenarios is None else list(scenarios)
    )
    require(len(frame) >= 2, "Evaluation frame must contain at least 2 candles")

    env_df = frame.copy()
    env_df.index = pd.to_datetime(env_df.index, utc=True).tz_localize(None)
    if "date_close" in env_df.columns:
        env_df["date_close"] = pd.to_datetime(
            env_df["date_close"], utc=True
        ).dt.tz_localize(None)

    env = gym.make(
        "TradingEnv",
        name="BTCUSD",
        df=env_df,
        positions=active_positions,
        trading_fees=0.0001,
        borrow_interest_rate=BORROW_INTEREST_RATE,
        initial_position=initial_position,
        verbose=0,
    )

    chosen_targets: list[float] = []
    try:
        state, _ = env.reset(seed=42)
        terminated = False
        truncated = False
        while not (terminated or truncated):
            action = int(agent.choose_action_eval(state))
            chosen_targets.append(float(active_positions[action]))
            state, _, terminated, truncated, _ = env.step(action)
    finally:
        env.close()

    n_steps = len(chosen_targets)
    closes = frame["close"].to_numpy(dtype=np.float64)
    opens = frame["open"].to_numpy(dtype=np.float64)

    rows = [
        replay_trajectory(
            closes[:n_steps],
            closes[1 : n_steps + 1],
            chosen_targets,
            scenario,
            initial_position=initial_position,
            initial_value=initial_value,
            exec_prices=opens[1 : n_steps + 1],
        )
        for scenario in active_scenarios
    ]
    return pd.DataFrame(rows)


def summarize_stress_results(results: pd.DataFrame) -> pd.DataFrame:
    """Aggregate per-run stress-test metrics by scenario (mean and median)."""
    require(not results.empty, "Stress-test results DataFrame is empty")
    return (
        results.groupby("scenario", sort=False)
        .agg(
            runs=("portfolio_return", "count"),
            fee_bps=("fee_bps", "first"),
            slippage_bps=("slippage_bps", "first"),
            cumulative_borrow=("cumulative_borrow", "first"),
            funding_rate_8h=("funding_rate_8h", "first"),
            mean_return=("portfolio_return", "mean"),
            median_return=("portfolio_return", "median"),
            mean_excess=("excess_return", "mean"),
            mean_friction_pct=("total_friction_pct", "mean"),
            mean_interest_cost=("total_interest_cost", "mean"),
            mean_funding_cost=("total_funding_cost", "mean"),
            mean_sharpe=("annualized_sharpe", "mean"),
            mean_max_drawdown=("max_drawdown", "mean"),
            liquidations=("liquidated", "sum"),
        )
        .reset_index()
    )

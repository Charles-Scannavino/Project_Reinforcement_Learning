import hashlib
import json
import tempfile
from importlib.metadata import version

import numpy as np
import pandas as pd
import torch
from gym_trading_env.utils.portfolio import TargetPortfolio

from src.agents.dqn import DoubleDQNAgent
from src.analyze_costs import account_step, reconcile
from src.analyze_final import risk_metrics
from src.analyze_training_strategy import (
    BUDGETS,
    ROOT,
    SEEDS,
    WINDOWS,
    load_run,
    run_name,
)
from src.evaluate_final import FINAL, MODEL_HASH
from src.trading_env import (
    BORROW_INTEREST_RATE,
    TRADING_FEES,
    make_env,
)

EXPERIMENTS = tuple(BUDGETS)

OUTPUT = ROOT / "results" / "training_strategy_diagnostics"


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_agent(run, seed, positions, state_dim):
    folder = ROOT / "results" / run

    config = json.loads((folder / "config.json").read_text(encoding="utf-8"))

    path = ROOT / "models" / run / "dqn.pt"

    weights = torch.load(
        path,
        map_location="cpu",
        weights_only=True,
    )

    if not all(torch.isfinite(value).all() for value in weights.values()):
        raise ValueError(f"Invalid weights: {run}")

    agent = DoubleDQNAgent(
        state_size=state_dim,
        n_actions=len(positions),
        hidden_size=config["hidden_size"],
        lr=config["lr"],
        gamma=config["gamma"],
        batch_size=config["batch_size"],
        buffer_size=config["buffer_size"],
        target_update_freq=config["target_update_freq"],
        seed=seed,
        device="cpu",
        use_layer_norm=config.get("layer_norm", False),
    )

    agent.q_network.load_state_dict(
        weights,
        strict=True,
    )

    agent.q_network.eval()
    agent.q_network.requires_grad_(False)

    return agent


def diagnose(window, experiment, seed):
    checked = load_run(window, experiment, seed)
    checked["state_dim"] = 7
    checked["feature_set"] = "base"

    positions = [-1, 0, 0.5, 1, 2]

    run = run_name(window, experiment, seed)

    expected = (
        pd.read_csv(ROOT / "results" / run / "validation.csv")
        .set_index("agent")
        .loc["DDQN"]
    )

    agent = load_agent(run, seed, positions, checked["state_dim"])

    env = make_env(
        "validation",
        feature_set=checked["feature_set"],
        window=window,
        positions=positions,
    )

    metadata = {
        "window": window,
        "experiment": experiment,
        "seed": seed,
        "run": run,
        "positions": json.dumps(positions),
        "n_actions": len(positions),
        "feature_set": checked["feature_set"],
        "state_dim": checked["state_dim"],
        "parameters": checked["parameters"],
    }

    try:
        state, info = env.reset(seed=seed)

        assert state.shape == (checked["state_dim"],), run
        env.action_space.seed(seed)

        initial_value = float(info["portfolio_valuation"])

        reconcile(initial_value, 1000.0)
        reconcile(info["position"], 0.0)

        old_position = float(info["position"])
        price_before = float(info["data_close"])

        portfolio = TargetPortfolio(
            position=old_position,
            value=initial_value,
            price=price_before,
        )

        values = [initial_value]
        prices = [price_before]

        dates = [pd.to_datetime(info["date"], utc=True)]

        counts = np.zeros(len(positions), dtype=int)
        records = []
        total_reward = 0.0
        action_changes = 0
        terminated = False
        truncated = False

        with torch.inference_mode():
            while not (terminated or truncated):
                action = int(agent.choose_action_eval(state))

                if not env.action_space.contains(action):
                    raise ValueError(f"Invalid action: {run}")

                new_position = positions[action]

                counts[action] += 1
                changed = old_position != new_position
                action_changes += int(changed)

                real_before = float(info["real_position"])

                reconcile(
                    portfolio.valorisation(price_before),
                    values[-1],
                )

                (
                    state,
                    reward,
                    terminated,
                    truncated,
                    info,
                ) = env.step(action)

                price_after = float(info["data_close"])

                cost = account_step(
                    portfolio=portfolio,
                    old_position=old_position,
                    new_position=new_position,
                    price_before=price_before,
                    price_after=price_after,
                    trading_fees=TRADING_FEES,
                    borrow_interest_rate=BORROW_INTEREST_RATE,
                )

                actual_value = float(info["portfolio_valuation"])

                reconcile(
                    cost["value_after"],
                    actual_value,
                )

                reconcile(
                    portfolio.real_position(price_after),
                    info["real_position"],
                )

                reconcile(
                    new_position,
                    info["position"],
                )

                reconcile(
                    np.log(actual_value / values[-1]),
                    reward,
                )

                total_reward += float(reward)

                date = pd.to_datetime(info["date"], utc=True)

                if date - dates[-1] != pd.Timedelta(hours=1):
                    raise ValueError(f"Invalid chronology: {run}")

                records.append(
                    {
                        **metadata,
                        "step": len(records) + 1,
                        "date_utc": date,
                        "action": action,
                        "target_position": new_position,
                        "real_position_before": real_before,
                        "real_position_after": float(info["real_position"]),
                        "position_changed": changed,
                        "price_before": price_before,
                        "price_after": price_after,
                        "reward": float(reward),
                        **cost,
                    }
                )

                values.append(actual_value)
                prices.append(price_after)
                dates.append(date)

                old_position = new_position
                price_before = price_after

        frame = pd.DataFrame(records)

        assert not terminated, run
        assert truncated, run
        assert len(frame) == expected["steps"], run

        assert action_changes == expected["action_changes"], run

        np.testing.assert_array_equal(
            counts,
            [expected[f"action_{i}_count"] for i in range(len(positions))],
        )

        reconcile(
            total_reward,
            expected["total_reward"],
        )

        metrics = env.unwrapped.get_metrics()

        actual_return = float(metrics["Portfolio Return"].strip("%")) / 100

        market_return = float(metrics["Market Return"].strip("%")) / 100

        reconcile(
            actual_return,
            expected["portfolio_return"],
        )

        reconcile(
            market_return,
            expected["market_return"],
        )

        risk = risk_metrics(values)
        market_risk = risk_metrics(prices)

        if abs(risk["total_return"] - actual_return) > 0.000050001:
            raise ValueError(f"Return reconciliation failed: {run}")

        if abs(market_risk["total_return"] - market_return) > 0.000050001:
            raise ValueError(f"Market reconciliation failed: {run}")

        if "exact_portfolio_return" in expected.index:
            reconcile(
                risk["total_return"],
                expected["exact_portfolio_return"],
            )

        fees = frame["commission"].sum()
        holding = frame["holding_pnl"].sum()
        interest = frame["interest_effect"].sum()
        net_pnl = values[-1] - initial_value

        reconcile(
            net_pnl,
            holding - fees + interest,
        )

        summary = {
            **metadata,
            **risk,
            "market_return": market_return,
            "historical_return": actual_return,
            "updates": checked["updates"],
            "initial_value": initial_value,
            "final_value": values[-1],
            "net_pnl": net_pnl,
            "commissions": fees,
            "commissions_pct_initial": (100 * fees / initial_value),
            "gross_notional": frame["gross_notional"].sum(),
            "cumulative_turnover": frame["turnover"].sum(),
            "holding_pnl": holding,
            "net_interest_effect": interest,
            "mean_target_position": frame["target_position"].mean(),
            "mean_abs_target_position": (frame["target_position"].abs().mean()),
            "mean_real_position": frame["real_position_before"].mean(),
            "mean_absolute_real_position": frame["real_position_before"].abs().mean(),
            "action_changes": action_changes,
            "action_change_rate_pct": (100 * action_changes / len(frame)),
            "max_reconciliation_error": frame["reconciliation_error"].abs().max(),
        }

        for i, count in enumerate(counts):
            summary[f"action_{i}_count"] = int(count)

        return frame, summary

    finally:
        env.close()


def protected_files():
    """Collect frozen artifacts and experimental inputs."""
    protected = [
        FINAL / "dqn.pt",
        FINAL / "config.json",
        FINAL / "evaluation_smoke.csv",
        FINAL / "model_sha256.txt",
        FINAL / "training.csv",
        ROOT / "eval" / "evaluation_results.csv",
    ]

    for window in WINDOWS:
        for experiment in EXPERIMENTS:
            for seed in SEEDS:
                run = run_name(window, experiment, seed)

                protected.append(ROOT / "models" / run / "dqn.pt")

                protected.extend(
                    ROOT / "results" / run / name
                    for name in (
                        "config.json",
                        "training.csv",
                        "validation.csv",
                    )
                )

    return protected


def main():
    if version("gym-trading-env") != "0.3.5":
        raise ValueError("Unexpected environment version")

    if OUTPUT.exists():
        raise FileExistsError(OUTPUT)

    torch.set_num_threads(1)

    protected = protected_files()

    hashes = {path: digest(path) for path in protected}

    if hashes[FINAL / "dqn.pt"] != MODEL_HASH:
        raise ValueError("Unexpected official model hash")

    traces = []
    summaries = []

    for window in WINDOWS:
        for experiment in EXPERIMENTS:
            for seed in SEEDS:
                trace, summary = diagnose(window, experiment, seed)

                traces.append(trace)
                summaries.append(summary)

                print(
                    f"OK {summary['run']} "
                    f"| Return "
                    f"{summary['total_return']:.4%} "
                    f"| Fees "
                    f"{summary['commissions']:.4f} "
                    f"| {len(summaries)}/108",
                    flush=True,
                )

    transactions = pd.concat(
        traces,
        ignore_index=True,
    )

    summary = pd.DataFrame(summaries)

    assert len(summary) == 108
    assert len(transactions) == 78948

    assert not summary.duplicated(["window", "experiment", "seed"]).any()

    assert np.isfinite(transactions.select_dtypes(include="number").to_numpy()).all()

    metrics = [
        "total_return",
        "max_drawdown",
        "hourly_volatility",
        "hourly_sharpe_rf0",
        "hourly_sortino_rf0",
        "commissions",
        "commissions_pct_initial",
        "gross_notional",
        "cumulative_turnover",
        "holding_pnl",
        "net_interest_effect",
        "mean_target_position",
        "mean_abs_target_position",
        "mean_absolute_real_position",
        "action_changes",
        "action_change_rate_pct",
    ]

    overall = summary.groupby("experiment")[metrics].mean().reset_index()

    by_window = summary.groupby(["experiment", "window"])[metrics].mean().reset_index()

    ratios = [
        "hourly_sharpe_rf0",
        "hourly_sortino_rf0",
    ]

    def add_ratio_counts(frame, keys):
        counts = summary.groupby(keys)[ratios].count()
        counts = counts.add_suffix("_valid_runs").reset_index()
        return frame.merge(counts, on=keys, validate="one_to_one")

    overall = add_ratio_counts(overall, ["experiment"])
    by_window = add_ratio_counts(by_window, ["experiment", "window"])

    for path, original in hashes.items():
        if digest(path) != original:
            raise RuntimeError(f"Protected file changed: {path}")

    with tempfile.TemporaryDirectory(dir=OUTPUT.parent) as temp:
        dest = ROOT / temp / "diagnostics"
        dest.mkdir()

        transactions.to_csv(
            dest / "transaction_history.csv",
            index=False,
        )

        summary.to_csv(
            dest / "run_summary.csv",
            index=False,
        )

        by_window.to_csv(
            dest / "summary_by_window.csv",
            index=False,
        )

        overall.to_csv(
            dest / "summary_global.csv",
            index=False,
        )

        if OUTPUT.exists():
            raise FileExistsError(OUTPUT)

        dest.rename(OUTPUT)

    print("\n===== GLOBAL DIAGNOSTICS =====")
    print(overall.to_string(index=False))

    print("\nTransitions:", len(transactions))
    print("Models checked:", len(summary))

    print("E13 DIAGNOSTICS OK")
    print("PROTECTED ARTIFACTS UNCHANGED")


if __name__ == "__main__":
    main()

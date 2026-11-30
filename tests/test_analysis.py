"""Unit tests for post-test analysis (no access to official data)."""

import numpy as np
import pandas as pd
import pytest

from src.analyze_final import TraceEnv, risk_metrics, summarize_trace


def test_risk_metrics_known_drawdown():
    metrics = risk_metrics([100, 120, 90, 110])
    assert metrics["total_return"] == pytest.approx(0.10)
    assert metrics["max_drawdown"] == pytest.approx(0.25)
    returns = np.array([0.20, -0.25, 110 / 90 - 1])
    assert metrics["hourly_volatility"] == pytest.approx(returns.std(ddof=1))
    assert metrics["hourly_sharpe_rf0"] == pytest.approx(
        returns.mean() / returns.std(ddof=1)
    )
    assert metrics["hourly_sortino_rf0"] == pytest.approx(
        returns.mean() / np.sqrt(np.mean(np.minimum(returns, 0) ** 2))
    )


def test_risk_metrics_constant():
    metrics = risk_metrics([100, 100, 100])
    assert metrics["max_drawdown"] == 0
    assert np.isnan(metrics["hourly_sharpe_rf0"])
    assert np.isnan(metrics["hourly_sortino_rf0"])


@pytest.mark.parametrize("values", [[100, 0, 100], [100, np.nan, 100], [100, 101]])
def test_invalid_valuations(values):
    with pytest.raises(
        ValueError, match="Expected at least three positive finite valuations"
    ):
        risk_metrics(values)


def test_trace_proxy_and_summary():
    class ToyEnv:
        def __init__(self):
            self.t = 0

        def info(self):
            return {
                "date": pd.Timestamp("2026-07-17") + pd.Timedelta(hours=self.t),
                "data_close": 100 + self.t,
                "portfolio_valuation": 100 + self.t,
                "position": 1 if self.t else 0,
                "real_position": 1 if self.t else 0,
            }

        def reset(self):
            self.t = 0
            return np.zeros(7), self.info()

        def step(self, action):
            assert action == 3
            self.t += 1
            reward = np.log((100 + self.t) / (99 + self.t))
            return np.zeros(7), reward, False, self.t == 2, self.info()

        def get_metrics(self):
            return {"Portfolio Return": "2.00%", "Market Return": "2.00%"}

    proxy = TraceEnv(ToyEnv())
    proxy.reset()
    proxy.step(3)
    proxy.step(3)
    assert proxy.get_metrics()["Portfolio Return"] == "2.00%"
    trace = pd.DataFrame(proxy.rows)
    result = pd.DataFrame(
        [
            {
                "episode": 1,
                "steps": 2,
                "portfolio_return": 0.02,
                "market_return": 0.02,
                "total_reward": np.log(1.02),
            }
        ]
    )
    risk, actions, behavior = summarize_trace(trace, result)
    assert len(risk) == 2
    assert actions["count"].sum() == 2
    assert actions.loc[actions["action"] == 3, "count"].item() == 2
    assert behavior["position_changes"].item() == 1
    assert behavior["mean_real_position_at_hour_start"].item() == 0.5

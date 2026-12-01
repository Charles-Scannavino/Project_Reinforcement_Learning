import json
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest
import torch

from src.trading_env import _make_env
from studies import execute_post_e16 as engine
from studies.stats_post_e16 import FINANCIAL, describe


def test_full_synthetic_resume(tmp_path, monkeypatch):
    train = pd.read_csv(engine.DEST / "entrainements.csv", keep_default_na=False)
    policies = pd.read_csv(engine.DEST / "politiques.csv", dtype={"code": str})
    monkeypatch.setattr(engine, "DEST", tmp_path)
    monkeypatch.setattr(engine, "verify_protocol", lambda: (train, policies))
    monkeypatch.setattr(engine, "frozen_snapshot", lambda: {})
    monkeypatch.setattr("sys.argv", ["runner", "--run"])
    engine.write_json(tmp_path / "execution_manifest.json", engine.manifest())
    weights, evaluated = {}, []
    monkeypatch.setattr(engine, "verify_completed", lambda r: weights.get(r["run_id"]))

    def fake_train(row):
        rid = row["run_id"]
        assert rid not in weights
        weights[rid] = {**row, "sha256": "hash-" + rid}
        if len(weights) == 2:
            raise InterruptedError

    def fake_episode(row, model, _path):
        if len(evaluated) == 3 and not interrupted:
            raise InterruptedError
        assert row.evaluation_id not in evaluated
        evaluated.append(row.evaluation_id)
        filtered = row.method != "glouton"
        return {
            **row._asdict(),
            "weight_sha256": model.sha256,
            "return_pct": float(filtered),
            "fees_usdt": 2 - filtered,
            "turnover": 2 - filtered,
            "drawdown_pct": 1,
            "abs_exposure": 0.5,
            "net_exposure": -0.5,
            "terminated": False,
        }

    interrupted = False
    monkeypatch.setattr(engine, "run", fake_train)
    monkeypatch.setattr(engine, "evaluate", fake_episode)
    with pytest.raises(InterruptedError):
        engine.main()
    with pytest.raises(InterruptedError):
        engine.main()
    interrupted = True
    engine.main()
    engine.main()
    assert (len(weights), len(evaluated)) == (84, 168)
    dest = tmp_path / "execution"
    report = json.loads((dest / "analyse.json").read_bytes())
    assert len(report) == 6
    assert next(iter(report.values()))["decision"] == "confirmé sur ces fenêtres"
    episode = next((dest / "episodes").glob("*.json"))
    record = json.loads(episode.read_bytes())
    record["result"]["return_pct"] += 1
    engine.write_json(episode, record)
    with pytest.raises(ValueError, match="Épisode modifié"):
        engine.main()
    weights[train.run_id.iloc[0]]["sha256"] = "alien"
    with pytest.raises(ValueError, match="Poids manquants ou modifiés"):
        engine.main()


@pytest.mark.parametrize("change", ["duplicate", "seed"])
def test_analysis_refuses_invalid_identity(change, tmp_path):
    p = pd.read_csv(engine.DEST / "politiques.csv", dtype={"code": str})
    if change == "duplicate":
        p.iloc[1] = p.iloc[0]
    else:
        p.loc[0, "seed"] = 44
    with pytest.raises(ValueError, match="Identités financières"):
        engine.analyze(p, tmp_path)


def test_seed_bootstrap_and_withdrawals():
    index = pd.MultiIndex.from_product(
        [range(45, 52), engine.WINDOWS], names=["seed", "window"]
    )
    delta = pd.DataFrame(-1.0, index=index, columns=FINANCIAL)
    delta.loc[51, "return_pct"] = 20
    result = describe(delta)
    assert result["retraits"]["51"] == -1
    assert len(result["retraits"]) == 7
    assert result["criteres"] == dict(
        bootstrap=False,
        fenetres=True,
        graines=False,
        retraits=False,
        frais=True,
        turnover=True,
        drawdown=True,
    )
    gain = np.array([-1] * 6 + [20])
    ids = np.random.default_rng(20261201).integers(0, 7, (10000, 7))
    np.testing.assert_allclose(
        result["ic95"], np.percentile(gain[ids].mean(axis=1), [2.5, 97.5])
    )
    delta.loc[:, "return_pct"] = 1.0
    delta.loc[(slice(None), ["V3", "V4"]), "return_pct"] = -0.5
    delta.loc[:, "fees_usdt"] = -1e-10
    delta.loc[:, "turnover"] = 0.0
    delta.loc[:, "drawdown_pct"] = 0.1
    checks = describe(delta)["criteres"]
    assert not any(checks[k] for k in ("fenetres", "frais", "turnover", "drawdown"))
    with pytest.raises(ValueError, match="incomplètes"):
        describe(delta.iloc[:-1])


@pytest.mark.parametrize("method", ["glouton", "combine", "confirmation", "seuil"])
def test_episode_policy_adapter(method, tmp_path, monkeypatch):
    row = SimpleNamespace(
        seed=51,
        window="V4",
        code="00000",
        method=method,
        model_run="synthetic",
        evaluation_id="synthetic_eval",
    )
    model = SimpleNamespace(
        positions="-1,0,1",
        feature_set="base",
        validation_observations=2,
        exact_portfolio_return=0.0,
        max_drawdown=0.0,
    )
    weights = tmp_path / "synthetic.bin"
    weights.write_bytes(b"synthetic")
    env = SimpleNamespace(
        observation_space=SimpleNamespace(shape=(3,)), close=lambda: None
    )
    agent = SimpleNamespace(
        q_network=torch.nn.Identity(), choose_action_eval=lambda state: 2
    )
    monkeypatch.setattr(engine, "make_env", lambda *args, **kwargs: env)
    monkeypatch.setattr(engine, "load_agent", lambda *args: agent)

    def replay(policy, *args, **kwargs):
        state = np.array([0.0, 0.0, 1.0])
        assert policy.choose_action_eval(state) == (
            1 if method in ("combine", "confirmation") else 2
        )
        assert policy.choose_action_eval(state) == 2
        trace = pd.DataFrame(
            [
                dict(
                    date_utc="2026-08-16",
                    commission=0.0,
                    holding_pnl=0.0,
                    interest_effect=0.0,
                    turnover=0.0,
                    target_position=1.0,
                )
            ]
        )
        return dict(
            frame=trace, terminated=False, values=[1000.0, 1000.0], initial_value=1000.0
        )

    monkeypatch.setattr(engine, "replay_financial", replay)
    result = engine.evaluate(row, model, weights)
    assert result["steps"] == 1
    assert result["return_pct"] == 0.0


@pytest.mark.parametrize("price", [101.0, 250.0])
def test_real_accounting_synthetic_prices(price):
    prices = [100.0, price, price]
    frame = pd.DataFrame(
        {"close": prices, "feature_x": prices},
        index=pd.date_range("2020-01-01", periods=3, freq="h"),
    )
    positions = [-1.0, 0.0, 1.0]
    env = _make_env(frame, positions=positions)
    try:
        replay = engine.replay_financial(
            SimpleNamespace(choose_action_eval=lambda state: 0), env, 45, positions
        )
    finally:
        env.close()
    assert replay["terminated"] == (price == 250.0)
    trace = replay["frame"]
    assert replay["values"][-1] - 1000 == pytest.approx(
        (trace.holding_pnl - trace.commission + trace.interest_effect).sum()
    )

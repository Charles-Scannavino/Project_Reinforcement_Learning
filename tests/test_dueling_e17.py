import pandas as pd
import pytest
import torch

from src.agents.dqn import DoubleDQNAgent
from studies import run_dueling_e17 as runner
from studies.dueling_e17 import DuelingDDQNAgent


def test_architecture_and_double_dqn_target():
    kwargs = dict(state_size=7, n_actions=7, hidden_size=128, seed=44)
    base = DoubleDQNAgent(**kwargs)
    agent = DuelingDDQNAgent(**kwargs)
    net = agent.q_network
    states = torch.eye(7)
    trunk = net.trunk(states)
    assert torch.equal(trunk, base.q_network.network[:-1](states))
    assert torch.equal(net.advantage(trunk), base.q_network(states))
    assert sum(p.numel() for p in net.parameters()) == 18568
    torch.testing.assert_close(net(states).mean(1, keepdim=True), net.value(trunk))
    assert not any(p.requires_grad for p in agent.target_network.parameters())
    assert {id(p) for p in agent.optimizer.param_groups[0]["params"]} == {
        id(p) for p in net.parameters()
    }
    with torch.no_grad():
        agent.target_network.advantage.bias.add_(torch.arange(7) * 10)
    actions = net(states).argmax(1, keepdim=True)
    torch.testing.assert_close(
        agent.next_q_values(states),
        agent.target_network(states).gather(1, actions)[:, 0],
    )


def test_resume_and_pairing(tmp_path, monkeypatch):
    row = {"run_id": "E17_01000_V1_seed42", "window": "V1", "seed": 42}
    control = pd.Series({"model_run": "temoin", **dict.fromkeys(runner.METRICS, 1.0)})
    calls = []

    def synthetic(current, out):
        calls.append(current)
        for name in ("config.json", "training.csv", "dqn.pt"):
            (out / name).write_bytes(b"fixture")
        return dict.fromkeys(runner.METRICS, 0.25)

    monkeypatch.setattr(runner, "DEST", tmp_path)
    monkeypatch.setattr(runner, "train_cell", synthetic)
    args = (row, control, "temoin-sha", {"source": "version"})
    first = runner.cell(*args)
    assert first["delta_return_pct"] == -0.75
    assert runner.cell(*args) == first
    (tmp_path / row["run_id"] / "dqn.pt").write_bytes(b"alteration")
    with pytest.raises(ValueError, match="Sortie modifiée"):
        runner.cell(*args)
    assert calls == [row]


def test_default_does_not_run(monkeypatch, tmp_path):
    monkeypatch.setattr(runner, "DEST", tmp_path / "campagne")
    monkeypatch.setattr(runner, "frozen_snapshot", dict)
    monkeypatch.setattr(runner, "paired_plan", list)
    monkeypatch.setattr("sys.argv", ["e17"])
    runner.main()
    assert not runner.DEST.exists()


def test_cell_integration_without_training(monkeypatch, tmp_path):
    rows = pd.read_csv(runner.OUTPUT / "experiment_plan.csv", keep_default_na=False)
    row = rows.loc[rows.experiment == "E14_01000"].iloc[0].to_dict()
    row.update(experiment="E17_01000", run_id="E17_01000_V1_seed42")
    frame = pd.DataFrame(
        {"close": [100.0, 101.0, 100.5], "feature_x": [0.1, 0.2, 0.1]},
        index=pd.date_range("2020-04-01", periods=3, freq="h", tz="UTC"),
    )
    monkeypatch.setattr(
        runner, "load_frames", lambda _: (frame, frame, frame.index[0], frame.index[-1])
    )

    def fake_loop(args, env, agent, plan, **kwargs):
        assert args.steps == 80000
        assert args.eval_freq == 0
        assert env.action_space.n == 7
        assert isinstance(agent, DuelingDDQNAgent)
        agent.updates = plan.updates_budget

    monkeypatch.setattr(runner.train, "train_loop", fake_loop)
    out = runner.train_cell(row, tmp_path)
    runner.write_json(tmp_path / "finance.json", out)
    assert out["steps"] == 2
    assert runner.read_json(tmp_path / "config.json")["architecture"] == "dueling"
    assert "value.weight" in torch.load(tmp_path / "dqn.pt", weights_only=True)

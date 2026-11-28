"""Test the final evaluator without official performance measurement."""

import numpy as np
import pandas as pd
import pytest
import torch

from src.evaluate_final import (
    CSV_COLUMNS,
    check_results,
    load_evaluation_data,
    load_final_agent,
    make_evaluation_env,
)
from src.teacher_evaluator import evaluate_agent


def test_frozen_model():
    agent = load_final_agent()

    assert not agent.q_network.training

    assert sum(p.numel() for p in agent.q_network.parameters()) == 18181

    assert all(not p.requires_grad for p in agent.q_network.parameters())

    action = agent.choose_action_eval(np.zeros(7, dtype=np.float32))

    assert action in range(5)


def test_internal_evaluation_data():
    frame = load_evaluation_data(official=False)

    assert len(frame) == 744

    assert frame.index.min() == pd.Timestamp("2026-07-17", tz="UTC")

    assert frame.index.max() == pd.Timestamp("2026-08-16 23:00:00", tz="UTC")


def test_teacher_evaluator(tmp_path):
    frame = load_evaluation_data(official=False)

    env = make_evaluation_env(frame)
    agent = load_final_agent()

    weights_before = {
        key: value.clone() for key, value in agent.q_network.state_dict().items()
    }

    output = tmp_path / "test.csv"

    try:
        result = evaluate_agent(
            agent,
            env.unwrapped,
            num_episodes=2,
            max_steps=None,
            render=False,
            csv_path=output,
        )

        check_results(result, 2)

        assert list(result.columns) == CSV_COLUMNS

        assert (result["steps"] == 743).all()

        assert output.is_file()

        for key, value in agent.q_network.state_dict().items():
            assert torch.equal(
                weights_before[key],
                value,
            )

    finally:
        env.close()


def test_invalid_csv():
    with pytest.raises(ValueError):
        check_results(
            pd.DataFrame({"wrong_column": [1]}),
            1,
        )

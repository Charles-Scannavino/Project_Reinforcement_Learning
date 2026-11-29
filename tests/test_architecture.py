"""Verify the configurable DDQN network architecture."""

import pytest
import torch

from src.agents.dqn import DoubleDQNAgent


@pytest.mark.parametrize(
    ("hidden_size", "expected_parameters"),
    [
        (32, 1477),
        (64, 4997),
        (128, 18181),
        (256, 69125),
    ],
)
def test_network_architecture(hidden_size, expected_parameters):
    agent = DoubleDQNAgent(
        state_size=7,
        n_actions=5,
        hidden_size=hidden_size,
        device="cpu",
    )

    states = torch.zeros((8, 7))

    with torch.no_grad():
        output = agent.q_network(states)

    assert output.shape == (8, 5)
    assert torch.isfinite(output).all()

    parameters = sum(p.numel() for p in agent.q_network.parameters() if p.requires_grad)

    assert parameters == expected_parameters

    target_parameters = sum(p.numel() for p in agent.target_network.parameters())

    assert target_parameters == expected_parameters

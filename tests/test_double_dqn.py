"""Verify Double DQN action selection and evaluation."""

import torch
from torch import nn

from src.agents.dqn import DoubleDQNAgent, DQNAgent


def test_double_dqn_action_selection():
    states = torch.zeros((4, 7))

    for agent_class, expected in [
        (DQNAgent, 5.0),
        (DoubleDQNAgent, 1.0),
    ]:
        agent = agent_class(device="cpu")

        agent.q_network = nn.Linear(7, 5)
        agent.target_network = nn.Linear(7, 5)

        with torch.no_grad():
            agent.q_network.weight.zero_()
            agent.target_network.weight.zero_()

            agent.q_network.bias.copy_(torch.tensor([0.0, 3.0, 0.0, 0.0, 0.0]))

            agent.target_network.bias.copy_(torch.tensor([5.0, 1.0, 0.0, 0.0, 0.0]))

            values = agent.next_q_values(states)

        torch.testing.assert_close(
            values,
            torch.full((4,), expected),
        )

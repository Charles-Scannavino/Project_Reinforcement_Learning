"""DDQN E10d avec décomposition de la tête Q en valeur et avantages."""

from copy import deepcopy

import torch
from torch import nn

from src.agents.dqn import DoubleDQNAgent, QNetwork


class DuelingNetwork(nn.Module):
    def __init__(self, base: QNetwork):
        super().__init__()
        self.trunk = base.network[:-1]
        self.advantage = base.network[-1]
        self.value = nn.Linear(self.advantage.in_features, 1)

    def forward(self, state):
        features = self.trunk(state)
        advantages = self.advantage(features)
        return self.value(features) + (advantages - advantages.mean(-1, keepdim=True))


class DuelingDDQNAgent(DoubleDQNAgent):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.q_network = DuelingNetwork(self.q_network).to(self.device)
        self.target_network = deepcopy(self.q_network).eval().requires_grad_(False)
        self.optimizer = torch.optim.Adam(
            self.q_network.parameters(), **self.optimizer.defaults
        )

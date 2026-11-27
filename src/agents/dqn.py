"""DQN adapted from TD3 to the trading environment."""

from copy import deepcopy

import numpy as np
import torch
from torch import nn


class QNetwork(nn.Module):
    def __init__(self, state_size=7, n_actions=5, hidden_size=128):
        super().__init__()

        self.network = nn.Sequential(
            nn.Linear(state_size, hidden_size),
            nn.ReLU(),
            nn.Linear(hidden_size, hidden_size),
            nn.ReLU(),
            nn.Linear(hidden_size, n_actions),
        )

    def forward(self, state):
        return self.network(state)


class ReplayBuffer:
    def __init__(self, capacity, state_size, seed):
        self.capacity = capacity
        self.rng = np.random.default_rng(seed)

        self.states = np.empty((capacity, state_size), dtype=np.float32)
        self.next_states = np.empty_like(self.states)
        self.actions = np.empty(capacity, dtype=np.int64)
        self.rewards = np.empty(capacity, dtype=np.float32)
        self.dones = np.empty(capacity, dtype=np.float32)

        self.cursor = 0
        self.size = 0

    def __len__(self):
        return self.size

    def add(self, state, action, reward, next_state, done):
        i = self.cursor

        self.states[i] = state
        self.actions[i] = action
        self.rewards[i] = reward
        self.next_states[i] = next_state
        self.dones[i] = done

        self.cursor = (i + 1) % self.capacity
        self.size = min(self.size + 1, self.capacity)

    def sample(self, batch_size):
        indices = self.rng.choice(self.size, size=batch_size, replace=False)

        return (
            self.states[indices],
            self.actions[indices],
            self.rewards[indices],
            self.next_states[indices],
            self.dones[indices],
        )


class DQNAgent:
    def __init__(
        self,
        state_size=7,
        n_actions=5,
        hidden_size=128,
        lr=0.0001,
        gamma=0.99,
        batch_size=64,
        buffer_size=50000,
        target_update_freq=250,
        seed=42,
        device="cpu",
    ):
        torch.manual_seed(seed)

        self.device = torch.device(device)
        self.n_actions = n_actions
        self.gamma = gamma
        self.batch_size = batch_size
        self.target_update_freq = target_update_freq
        self.updates = 0
        self.rng = np.random.default_rng(seed)

        self.q_network = QNetwork(state_size, n_actions, hidden_size).to(self.device)

        self.target_network = deepcopy(self.q_network).eval()

        self.target_network.requires_grad_(False)

        self.optimizer = torch.optim.Adam(self.q_network.parameters(), lr=lr)

        self.loss_fn = nn.MSELoss()

        self.buffer = ReplayBuffer(buffer_size, state_size, seed + 1)

    def choose_action(self, state, epsilon):
        if self.rng.random() < epsilon:
            return int(self.rng.integers(self.n_actions))

        return self.choose_action_eval(state)

    @torch.no_grad()
    def choose_action_eval(self, state):
        tensor = torch.as_tensor(
            state,
            dtype=torch.float32,
            device=self.device,
        ).unsqueeze(0)

        values = self.q_network(tensor)

        return int(values.argmax(dim=1).item())

    def next_q_values(self, next_states):
        return self.target_network(next_states).max(dim=1).values

    def train_step(self):
        if len(self.buffer) < self.batch_size:
            return None

        states, actions, rewards, next_states, dones = self.buffer.sample(
            self.batch_size
        )

        states = torch.as_tensor(states, device=self.device)
        actions = torch.as_tensor(actions, device=self.device)
        rewards = torch.as_tensor(rewards, device=self.device)
        next_states = torch.as_tensor(next_states, device=self.device)
        dones = torch.as_tensor(dones, device=self.device)

        current_q = self.q_network(states).gather(1, actions.unsqueeze(1)).squeeze(1)

        with torch.no_grad():
            next_q = self.next_q_values(next_states)

            targets = rewards + self.gamma * (1.0 - dones) * next_q

        loss = self.loss_fn(current_q, targets)

        if not torch.isfinite(loss):
            raise RuntimeError("Non-finite DQN loss")

        self.optimizer.zero_grad()
        loss.backward()
        self.optimizer.step()

        self.updates += 1

        if self.updates % self.target_update_freq == 0:
            self.target_network.load_state_dict(self.q_network.state_dict())

        return float(loss.item())


class DoubleDQNAgent(DQNAgent):
    def next_q_values(self, next_states):
        next_actions = self.q_network(next_states).argmax(dim=1, keepdim=True)

        return self.target_network(next_states).gather(1, next_actions).squeeze(1)

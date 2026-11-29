"""Proportional prioritized replay for exploratory Double DQN."""

import numpy as np
import torch

from src.agents.dqn import DoubleDQNAgent, ReplayBuffer


class PrioritizedReplayBuffer(ReplayBuffer):
    """Sum/min segment trees; independent sampling with replacement."""

    def __init__(self, capacity, state_size, seed, alpha=0.6, epsilon=1e-6):
        if capacity < 1 or not np.isfinite(alpha) or not 0 <= alpha <= 1:
            raise ValueError("Invalid capacity or alpha")
        if not np.isfinite(epsilon) or epsilon <= 0:
            raise ValueError("Invalid priority epsilon")
        super().__init__(capacity, state_size, seed)
        self.alpha = alpha
        self.epsilon = epsilon
        self.leaf = 1 << (capacity - 1).bit_length()
        self.sums = np.zeros(2 * self.leaf, dtype=np.float64)
        self.mins = np.full(2 * self.leaf, np.inf, dtype=np.float64)
        self.max_priority = 1.0

    def _set(self, indices, priorities):
        nodes = np.asarray(indices, dtype=np.int64) + self.leaf
        masses = np.asarray(priorities, dtype=np.float64) ** self.alpha
        if not np.isfinite(masses).all() or (masses <= 0).any():
            raise ValueError("Invalid priority mass")
        self.sums[nodes] = masses
        self.mins[nodes] = masses
        while (nodes > 1).any():
            nodes = np.unique(nodes // 2)
            self.sums[nodes] = self.sums[2 * nodes] + self.sums[2 * nodes + 1]
            self.mins[nodes] = np.minimum(
                self.mins[2 * nodes], self.mins[2 * nodes + 1]
            )

    def add(self, state, action, reward, next_state, done):
        i = self.cursor
        super().add(state, action, reward, next_state, done)
        self._set([i], [self.max_priority])

    def sample(self, batch_size, beta):
        if self.size == 0 or batch_size < 1 or not 0 <= beta <= 1:
            raise ValueError("Invalid sample request")
        total = self.sums[1]
        masses = self.rng.random(batch_size) * total
        nodes = np.ones(batch_size, dtype=np.int64)
        while nodes[0] < self.leaf:
            left = 2 * nodes
            go_right = masses >= self.sums[left]
            masses -= np.where(go_right, self.sums[left], 0.0)
            nodes = left + go_right.astype(np.int64)
        indices = nodes - self.leaf
        if (indices >= self.size).any():
            raise RuntimeError("Sampled an unused leaf")
        # Normalize by the maximum IS weight among all occupied leaves.
        weights = (self.sums[nodes] / self.mins[1]) ** (-beta)
        return (
            self.states[indices],
            self.actions[indices],
            self.rewards[indices],
            self.next_states[indices],
            self.dones[indices],
            indices,
            weights.astype(np.float32),
        )

    def update_priorities(self, indices, td_errors):
        indices = np.asarray(indices, dtype=np.int64)
        errors = np.asarray(td_errors, dtype=np.float64)
        if (
            indices.ndim != 1
            or errors.shape != indices.shape
            or not len(indices)
            or (indices < 0).any()
            or (indices >= self.size).any()
            or not np.isfinite(errors).all()
        ):
            raise ValueError("Invalid priority update")
        unique, inverse = np.unique(indices, return_inverse=True)
        priorities = np.zeros(len(unique), dtype=np.float64)
        # Repeated draws update each leaf to the largest absolute TD error.
        np.maximum.at(priorities, inverse, np.abs(errors) + self.epsilon)
        self.max_priority = max(self.max_priority, float(priorities.max()))
        self._set(unique, priorities)


class PrioritizedDoubleDQNAgent(DoubleDQNAgent):
    def __init__(
        self,
        *,
        per_alpha=0.6,
        per_beta_start=0.4,
        per_beta_end=1.0,
        per_updates=19751,
        **kwargs,
    ):
        if not 0 <= per_beta_start <= per_beta_end <= 1 or per_updates < 1:
            raise ValueError("Invalid beta schedule")
        super().__init__(**kwargs)
        self.buffer = PrioritizedReplayBuffer(
            kwargs.get("buffer_size", 50000),
            kwargs.get("state_size", 7),
            kwargs.get("seed", 42) + 1,
            alpha=per_alpha,
        )
        self.beta_start = per_beta_start
        self.beta_end = per_beta_end
        self.per_updates = per_updates

    def beta_at(self, update):
        if self.per_updates == 1:
            return self.beta_end
        progress = min(max(update, 0) / (self.per_updates - 1), 1.0)
        return self.beta_start + progress * (self.beta_end - self.beta_start)

    def train_step(self):
        if len(self.buffer) < self.batch_size:
            return None
        states, actions, rewards, next_states, dones, indices, weights = (
            self.buffer.sample(self.batch_size, self.beta_at(self.updates))
        )
        states, actions, rewards, next_states, dones, weights = (
            torch.as_tensor(x, device=self.device)
            for x in (states, actions, rewards, next_states, dones, weights)
        )
        current_q = self.q_network(states).gather(1, actions.unsqueeze(1)).squeeze(1)
        with torch.no_grad():
            targets = rewards + self.gamma * (1.0 - dones) * self.next_q_values(
                next_states
            )
        td = targets - current_q
        loss = (weights * td.square()).mean()
        if not torch.isfinite(loss):
            raise RuntimeError("Non-finite PER loss")
        self.optimizer.zero_grad()
        loss.backward()
        self.optimizer.step()
        self.buffer.update_priorities(indices, td.detach().cpu().numpy())
        self.updates += 1
        if self.updates % self.target_update_freq == 0:
            self.target_network.load_state_dict(self.q_network.state_dict())
        return float(loss.item())

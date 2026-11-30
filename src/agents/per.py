"""Proportional Prioritized Experience Replay (PER) for Double DQN.

Implements Schaul et al. (2015) proportional prioritization backed by vectorized
sum, min, and max segment trees:

    ``P(i) = p_i^alpha / sum_k p_k^alpha``,   ``p_i = |delta_i| + epsilon``
    ``w_i = (P(i) / P_ref)^(-beta)``

Default arguments preserve exact historical E8 behavior (independent draws,
global-min IS normalization, sticky ``max_priority >= 1.0``). Three V2 fixes are
strictly opt-in:

1. ``stratified=True``: stratified segment sampling across ``batch_size`` bins.
2. ``is_norm="batch"``: mini-batch maximum IS weight normalization (eliminating
   global-minimum weight collapse when a single buffer entry has tiny TD error).
3. ``dynamic_max_priority=True``: tracks the true active leaf maximum priority
   via the ``maxs`` segment tree instead of keeping sticky ``1.0``.
"""

from __future__ import annotations

from typing import Any

import numpy as np
import torch

from src.agents.dqn import DoubleDQNAgent, ReplayBuffer


class PrioritizedReplayBuffer(ReplayBuffer):
    """Segment-tree proportional PER buffer with optional V2 stability fixes."""

    def __init__(
        self,
        capacity: int,
        state_size: int,
        seed: int,
        alpha: float = 0.6,
        epsilon: float = 1e-6,
        *,
        stratified: bool = False,
        is_norm: str = "global",
        dynamic_max_priority: bool = False,
    ) -> None:
        """Initialize ring buffers and power-of-two sum/min/max segment trees.

        Args:
            capacity: Maximum number of stored transitions.
            state_size: Observation dimensionality.
            seed: RNG seed controlling prioritized draws.
            alpha: Prioritization exponent in ``[0, 1]`` (0 recovers uniform replay).
            epsilon: Positive priority floor ensuring non-zero sampling probability.
            stratified: Sample one transition per equal-mass stratum (Schaul et al.).
            is_norm: IS weight normalization mode: ``"global"`` (historical E8
                ``min_k p_k^alpha`` across the full buffer) or ``"batch"``
                (mini-batch max weight normalization preventing IS collapse).
            dynamic_max_priority: Assign newly inserted transitions the active
                buffer maximum priority tracked by ``self.maxs[1]`` rather than a
                monotonically non-decreasing ``max_priority >= 1.0``.
        """
        if capacity < 1 or not np.isfinite(alpha) or not 0 <= alpha <= 1:
            raise ValueError("Invalid capacity or alpha")
        if not np.isfinite(epsilon) or epsilon <= 0:
            raise ValueError("Invalid priority epsilon")
        if is_norm not in ("global", "batch"):
            raise ValueError(f"Invalid IS normalization mode: {is_norm}")

        super().__init__(capacity, state_size, seed)
        self.alpha = float(alpha)
        self.epsilon = float(epsilon)
        self.stratified = stratified
        self.is_norm = is_norm
        self.dynamic_max_priority = dynamic_max_priority

        self.leaf = 1 << (capacity - 1).bit_length()
        self.sums = np.zeros(2 * self.leaf, dtype=np.float64)
        self.mins = np.full(2 * self.leaf, np.inf, dtype=np.float64)
        self.maxs = np.zeros(2 * self.leaf, dtype=np.float64)
        self.max_priority = 1.0

    def _set(self, indices: np.ndarray | list[int], priorities: Any) -> None:
        """Write leaf priorities ``p_i`` and propagate sum/min/max trees to root."""
        nodes = np.asarray(indices, dtype=np.int64) + self.leaf
        raw_priorities = np.asarray(priorities, dtype=np.float64)
        masses = raw_priorities**self.alpha
        if (
            not np.isfinite(raw_priorities).all()
            or (raw_priorities <= 0).any()
            or not np.isfinite(masses).all()
            or (masses <= 0).any()
        ):
            raise ValueError("Invalid priority mass")

        self.sums[nodes] = masses
        self.mins[nodes] = masses
        self.maxs[nodes] = raw_priorities

        while (nodes > 1).any():
            nodes = np.unique(nodes // 2)
            left = 2 * nodes
            right = left + 1
            self.sums[nodes] = self.sums[left] + self.sums[right]
            self.mins[nodes] = np.minimum(self.mins[left], self.mins[right])
            self.maxs[nodes] = np.maximum(self.maxs[left], self.maxs[right])

    def add(
        self,
        state: np.ndarray,
        action: int,
        reward: float,
        next_state: np.ndarray,
        done: bool | float,
    ) -> None:
        """Insert a transition with current maximum priority so it is replayed soon."""
        idx = self.cursor
        init_priority = (
            float(self.maxs[1])
            if (self.dynamic_max_priority and self.size > 0)
            else self.max_priority
        )
        super().add(state, action, reward, next_state, done)
        self._set([idx], [init_priority])
        if self.dynamic_max_priority:
            self.max_priority = float(self.maxs[1])

    def sample(
        self,
        batch_size: int,
        beta: float,
    ) -> tuple[
        np.ndarray,
        np.ndarray,
        np.ndarray,
        np.ndarray,
        np.ndarray,
        np.ndarray,
        np.ndarray,
    ]:
        """Sample a prioritized mini-batch and normalized importance-sampling weights.

        Args:
            batch_size: Number of transitions to draw.
            beta: IS bias-correction exponent in ``[0, 1]``.

        Returns:
            Tuple ``(states, actions, rewards, next_states, dones, indices, weights)``
            where ``weights`` are ``float32`` normalized IS weights in ``(0, 1]``.
        """
        if self.size == 0 or batch_size < 1 or not 0 <= beta <= 1:
            raise ValueError("Invalid sample request")

        total = float(self.sums[1])
        if self.stratified:
            segment = total / batch_size
            offsets = np.arange(batch_size, dtype=np.float64)
            masses = (offsets + self.rng.random(batch_size)) * segment
            # Clamp strictly below total so float rounding stays on active leaves.
            masses = np.minimum(masses, np.nextafter(total, 0.0))
        else:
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

        sampled_masses = self.sums[nodes]
        ref_min = (
            float(sampled_masses.min())
            if self.is_norm == "batch"
            else float(self.mins[1])
        )
        weights = (sampled_masses / ref_min) ** (-beta)

        return (
            self.states[indices],
            self.actions[indices],
            self.rewards[indices],
            self.next_states[indices],
            self.dones[indices],
            indices,
            weights.astype(np.float32),
        )

    def update_priorities(
        self,
        indices: np.ndarray | list[int],
        td_errors: np.ndarray | list[float],
    ) -> None:
        """Update leaf priorities from absolute TD errors ``|delta_i| + epsilon``."""
        idx_arr = np.asarray(indices, dtype=np.int64)
        err_arr = np.asarray(td_errors, dtype=np.float64)
        if (
            idx_arr.ndim != 1
            or err_arr.shape != idx_arr.shape
            or not len(idx_arr)
            or (idx_arr < 0).any()
            or (idx_arr >= self.size).any()
            or not np.isfinite(err_arr).all()
        ):
            raise ValueError("Invalid priority update")

        unique, inverse = np.unique(idx_arr, return_inverse=True)
        priorities = np.zeros(len(unique), dtype=np.float64)
        # Repeated draws update each leaf to its largest absolute TD error.
        np.maximum.at(priorities, inverse, np.abs(err_arr) + self.epsilon)
        self._set(unique, priorities)

        if self.dynamic_max_priority:
            self.max_priority = float(self.maxs[1])
        else:
            self.max_priority = max(self.max_priority, float(priorities.max()))


class PrioritizedDoubleDQNAgent(DoubleDQNAgent):
    """Double DQN agent equipped with proportional Prioritized Experience Replay.

    Overrides :meth:`DQNAgent._make_buffer` so only the prioritized buffer is
    allocated (zero wasted memory on a throwaway uniform ``ReplayBuffer``).
    Supports both MSE and Huber losses weighted by IS weights ``w_i`` as well as
    optional gradient clipping and LayerNorm inherited from :class:`DQNAgent`.
    """

    def __init__(
        self,
        *,
        per_alpha: float = 0.6,
        per_beta_start: float = 0.4,
        per_beta_end: float = 1.0,
        per_updates: int = 19751,
        per_epsilon: float = 1e-6,
        per_stratified: bool = False,
        per_is_norm: str = "global",
        per_dynamic_max_priority: bool = False,
        **kwargs: Any,
    ) -> None:
        """Initialize Double DQN with a proportional PER buffer and beta schedule.

        Args:
            per_alpha: Priority exponent in ``[0, 1]``.
            per_beta_start: Initial IS exponent at update 0.
            per_beta_end: Final IS exponent at ``per_updates - 1``.
            per_updates: Total planned optimizer updates for linear beta annealing.
            per_epsilon: Positive priority floor added to ``|TD error|``.
            per_stratified: Enable Schaul et al. stratified segment sampling.
            per_is_norm: IS normalization mode (``"global"`` or ``"batch"``).
            per_dynamic_max_priority: Track true active leaf max priority.
            **kwargs: Forwarded to :class:`DoubleDQNAgent`.
        """
        if not 0 <= per_beta_start <= per_beta_end <= 1 or per_updates < 1:
            raise ValueError("Invalid beta schedule")

        self.per_alpha = float(per_alpha)
        self.per_epsilon = float(per_epsilon)
        self.per_stratified = per_stratified
        self.per_is_norm = per_is_norm
        self.per_dynamic_max_priority = per_dynamic_max_priority
        self.beta_start = float(per_beta_start)
        self.beta_end = float(per_beta_end)
        self.per_updates = int(per_updates)

        super().__init__(**kwargs)
        self.buffer: PrioritizedReplayBuffer

    def _make_buffer(
        self,
        buffer_size: int,
        state_size: int,
        seed: int,
    ) -> PrioritizedReplayBuffer:
        """Construct the PER buffer directly during ``super().__init__``."""
        return PrioritizedReplayBuffer(
            buffer_size,
            state_size,
            seed,
            alpha=self.per_alpha,
            epsilon=self.per_epsilon,
            stratified=self.per_stratified,
            is_norm=self.per_is_norm,
            dynamic_max_priority=self.per_dynamic_max_priority,
        )

    def beta_at(self, update: int) -> float:
        """Linearly anneal the IS exponent from ``beta_start`` to ``beta_end``."""
        if self.per_updates == 1:
            return self.beta_end
        progress = min(max(update, 0) / (self.per_updates - 1), 1.0)
        return self.beta_start + progress * (self.beta_end - self.beta_start)

    def train_step(self) -> float | None:
        """Sample a PER batch, run an IS-weighted TD step, and update priorities."""
        if len(self.buffer) < self.batch_size:
            return None

        states, actions, rewards, next_states, dones, indices, weights = (
            self.buffer.sample(self.batch_size, self.beta_at(self.updates))
        )
        states_t, actions_t, rewards_t, next_states_t, dones_t, weights_t = (
            torch.as_tensor(arr, device=self.device)
            for arr in (states, actions, rewards, next_states, dones, weights)
        )

        current_q = (
            self.q_network(states_t).gather(1, actions_t.unsqueeze(1)).squeeze(1)
        )
        with torch.no_grad():
            targets = rewards_t + self.gamma * (1.0 - dones_t) * self.next_q_values(
                next_states_t
            )

        td = targets - current_q
        elementwise_loss = self._elementwise_loss(current_q, targets)
        loss = (weights_t * elementwise_loss).mean()

        self._step_optimizer(loss, error_label="PER")
        self.buffer.update_priorities(indices, td.detach().cpu().numpy())
        self._sync_target_if_due()
        return float(loss.item())

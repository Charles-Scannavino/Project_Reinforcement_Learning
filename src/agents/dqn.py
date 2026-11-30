"""Deep Q-Network (DQN) and Double DQN agents for discrete-action trading.

Adapted from Course Lab 3 (DQN/Double DQN) to the hourly BTC/USDT trading MDP.
Default constructor arguments preserve exact historical E1-E11 architecture and
training dynamics (18,181 parameters for ``state_size=7, hidden_size=128,
n_actions=5``). Optional V2 stabilization features (Huber loss, gradient-norm
clipping, LayerNorm) are strictly opt-in.
"""

from __future__ import annotations

from copy import deepcopy

import numpy as np
import torch
from torch import nn

from src.rl_trading.io import require


class QNetwork(nn.Module):
    """Multi-layer perceptron approximating action-values ``Q_theta(s, a)``.

    Maps state tensors of shape ``(B, state_size)`` to Q-value tensors of shape
    ``(B, n_actions)``. When ``use_layer_norm=False`` (default), the network is
    a 2-hidden-layer ReLU MLP whose ``state_dict`` keys (``network.0.*``,
    ``network.2.*``, ``network.4.*``) match all frozen E1-E11 checkpoints.
    """

    def __init__(
        self,
        state_size: int = 7,
        n_actions: int = 5,
        hidden_size: int = 128,
        *,
        use_layer_norm: bool = False,
    ) -> None:
        """Build the Q-value MLP.

        Args:
            state_size: Observation dimension (7 for base, 10 for momentum,
                9 for log-spread normalized features).
            n_actions: Number of discrete target exposure levels.
            hidden_size: Width of both hidden fully-connected layers.
            use_layer_norm: Insert ``nn.LayerNorm(hidden_size)`` before each ReLU
                activation to stabilize value scale under regime shifts.
        """
        super().__init__()
        require(state_size >= 1, "state_size must be >= 1")
        require(n_actions >= 2, "n_actions must be >= 2")
        require(hidden_size >= 1, "hidden_size must be >= 1")

        layers: list[nn.Module] = [nn.Linear(state_size, hidden_size)]
        if use_layer_norm:
            layers.append(nn.LayerNorm(hidden_size))
        layers.append(nn.ReLU())
        layers.append(nn.Linear(hidden_size, hidden_size))
        if use_layer_norm:
            layers.append(nn.LayerNorm(hidden_size))
        layers.append(nn.ReLU())
        layers.append(nn.Linear(hidden_size, n_actions))

        self.network = nn.Sequential(*layers)

    def forward(self, state: torch.Tensor) -> torch.Tensor:
        """Evaluate Q-values for a batch of states.

        Args:
            state: Float tensor of shape ``(B, state_size)``.

        Returns:
            Action-value tensor of shape ``(B, n_actions)``.
        """
        return self.network(state)


class ReplayBuffer:
    """Fixed-capacity circular buffer with uniform sampling without replacement."""

    def __init__(self, capacity: int, state_size: int, seed: int) -> None:
        """Allocate contiguous NumPy ring buffers.

        Args:
            capacity: Maximum number of stored transitions.
            state_size: Observation vector dimensionality.
            seed: RNG seed controlling uniform mini-batch draws.
        """
        require(capacity >= 1, "ReplayBuffer capacity must be >= 1")
        require(state_size >= 1, "ReplayBuffer state_size must be >= 1")
        self.capacity = capacity
        self.rng = np.random.default_rng(seed)

        self.states = np.empty((capacity, state_size), dtype=np.float32)
        self.next_states = np.empty_like(self.states)
        self.actions = np.empty(capacity, dtype=np.int64)
        self.rewards = np.empty(capacity, dtype=np.float32)
        self.dones = np.empty(capacity, dtype=np.float32)

        self.cursor = 0
        self.size = 0

    def __len__(self) -> int:
        """Return the number of currently stored transitions."""
        return self.size

    def add(
        self,
        state: np.ndarray,
        action: int,
        reward: float,
        next_state: np.ndarray,
        done: bool | float,
    ) -> None:
        """Append one transition ``(s_t, a_t, r_t, s_{t+1}, d_t)`` to the buffer."""
        idx = self.cursor
        self.states[idx] = state
        self.actions[idx] = action
        self.rewards[idx] = reward
        self.next_states[idx] = next_state
        self.dones[idx] = done

        self.cursor = (idx + 1) % self.capacity
        self.size = min(self.size + 1, self.capacity)

    def sample(
        self,
        batch_size: int,
    ) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
        """Draw a uniform mini-batch of transitions without replacement.

        Returns:
            Tuple ``(states, actions, rewards, next_states, dones)`` with shapes
            ``(B, D)``, ``(B,)``, ``(B,)``, ``(B, D)``, and ``(B,)``.
        """
        indices = self.rng.choice(self.size, size=batch_size, replace=False)
        return (
            self.states[indices],
            self.actions[indices],
            self.rewards[indices],
            self.next_states[indices],
            self.dones[indices],
        )


class DQNAgent:
    """Vanilla Deep Q-Network agent (Mnih et al., 2015).

    Minimizes temporal-difference error against the standard Bellman target:

        ``y_t = r_t + gamma * (1 - d_t) * max_a Q_{theta^-}(s_{t+1}, a)``

    where ``theta^-`` denotes a periodically hard-synced target network.
    """

    def __init__(
        self,
        state_size: int = 7,
        n_actions: int = 5,
        hidden_size: int = 128,
        lr: float = 0.0001,
        gamma: float = 0.99,
        batch_size: int = 64,
        buffer_size: int = 50000,
        target_update_freq: int = 250,
        seed: int = 42,
        device: str = "cpu",
        *,
        loss_type: str = "mse",
        huber_delta: float = 1.0,
        grad_clip: float | None = None,
        use_layer_norm: bool = False,
    ) -> None:
        """Initialize online/target Q-networks, Adam optimizer, and replay buffer.

        Args:
            state_size: Dimension of environment observations.
            n_actions: Number of discrete actions.
            hidden_size: Width of both MLP hidden layers.
            lr: Adam learning rate.
            gamma: MDP discount factor in ``[0, 1]``.
            batch_size: Mini-batch size per optimizer step.
            buffer_size: Replay buffer capacity.
            target_update_freq: Hard target-network sync period (optimizer updates).
            seed: Base random seed for PyTorch weight init, exploration, and replay.
            device: PyTorch device string (``"cpu"`` or ``"cuda"``).
            loss_type: TD loss function, either ``"mse"`` (historical default) or
                ``"huber"`` (smooth L1 clipping outlier TD errors).
            huber_delta: Transition threshold for Huber loss (must be positive).
            grad_clip: Optional global L2 gradient-norm clip threshold (``None``
                disables clipping to match historical behavior).
            use_layer_norm: Enable LayerNorm inside :class:`QNetwork`.
        """
        require(loss_type in ("mse", "huber"), f"Unsupported loss_type: {loss_type}")
        require(
            np.isfinite(huber_delta) and huber_delta > 0.0,
            "huber_delta must be finite and positive",
        )
        if grad_clip is not None:
            require(
                np.isfinite(grad_clip) and grad_clip > 0.0,
                "grad_clip must be finite and positive",
            )

        torch.manual_seed(seed)

        self.device = torch.device(device)
        self.n_actions = n_actions
        self.gamma = gamma
        self.batch_size = batch_size
        self.target_update_freq = target_update_freq
        self.loss_type = loss_type
        self.huber_delta = float(huber_delta)
        self.grad_clip = None if grad_clip is None else float(grad_clip)
        self.use_layer_norm = use_layer_norm
        self.updates = 0
        self.rng = np.random.default_rng(seed)

        self.q_network = QNetwork(
            state_size,
            n_actions,
            hidden_size,
            use_layer_norm=use_layer_norm,
        ).to(self.device)
        self.target_network = deepcopy(self.q_network).eval()
        self.target_network.requires_grad_(False)

        self.optimizer = torch.optim.Adam(self.q_network.parameters(), lr=lr)
        self.loss_fn: nn.Module = (
            nn.MSELoss() if loss_type == "mse" else nn.HuberLoss(delta=self.huber_delta)
        )
        self.buffer = self._make_buffer(buffer_size, state_size, seed + 1)

    def _make_buffer(
        self,
        buffer_size: int,
        state_size: int,
        seed: int,
    ) -> ReplayBuffer:
        """Instantiate the replay buffer (overridden by PER to avoid extra alloc)."""
        return ReplayBuffer(buffer_size, state_size, seed)

    def _elementwise_loss(
        self,
        current_q: torch.Tensor,
        targets: torch.Tensor,
    ) -> torch.Tensor:
        """Compute unreduced per-transition TD loss tensor of shape ``(B,)``."""
        if self.loss_type == "huber":
            return nn.functional.huber_loss(
                current_q,
                targets,
                reduction="none",
                delta=self.huber_delta,
            )
        return (targets - current_q).square()

    def _step_optimizer(self, loss: torch.Tensor, *, error_label: str = "DQN") -> None:
        """Validate finiteness, backpropagate, optionally clip gradients, and step."""
        if not torch.isfinite(loss):
            raise RuntimeError(f"Non-finite {error_label} loss")
        self.optimizer.zero_grad()
        loss.backward()
        if self.grad_clip is not None:
            nn.utils.clip_grad_norm_(self.q_network.parameters(), self.grad_clip)
        self.optimizer.step()

    def _sync_target_if_due(self) -> None:
        """Increment update counter and hard-copy online weights when scheduled."""
        self.updates += 1
        if self.updates % self.target_update_freq == 0:
            self.target_network.load_state_dict(self.q_network.state_dict())

    def choose_action(self, state: np.ndarray, epsilon: float) -> int:
        """Select an action using an epsilon-greedy exploration policy."""
        if self.rng.random() < epsilon:
            return int(self.rng.integers(self.n_actions))
        return self.choose_action_eval(state)

    @torch.no_grad()
    def choose_action_eval(self, state: np.ndarray) -> int:
        """Select the greedy action ``argmax_a Q_theta(s, a)`` in eval mode safely.

        Temporarily switches ``q_network`` to ``eval()`` mode under ``torch.no_grad()``
        and restores its prior training mode upon exit.
        """
        was_training = self.q_network.training
        self.q_network.eval()
        try:
            tensor = torch.as_tensor(
                state,
                dtype=torch.float32,
                device=self.device,
            ).unsqueeze(0)
            values = self.q_network(tensor)
            return int(values.argmax(dim=1).item())
        finally:
            if was_training:
                self.q_network.train()

    def next_q_values(self, next_states: torch.Tensor) -> torch.Tensor:
        """Bootstrap next-state values ``max_a Q_{theta^-}(s_{t+1}, a)``."""
        return self.target_network(next_states).max(dim=1).values

    def train_step(self) -> float | None:
        """Run one mini-batch TD gradient step, returning scalar loss or ``None``."""
        if len(self.buffer) < self.batch_size:
            return None

        states, actions, rewards, next_states, dones = self.buffer.sample(
            self.batch_size
        )

        states_t = torch.as_tensor(states, device=self.device)
        actions_t = torch.as_tensor(actions, device=self.device)
        rewards_t = torch.as_tensor(rewards, device=self.device)
        next_states_t = torch.as_tensor(next_states, device=self.device)
        dones_t = torch.as_tensor(dones, device=self.device)

        current_q = (
            self.q_network(states_t).gather(1, actions_t.unsqueeze(1)).squeeze(1)
        )

        with torch.no_grad():
            next_q = self.next_q_values(next_states_t)
            targets = rewards_t + self.gamma * (1.0 - dones_t) * next_q

        loss = self.loss_fn(current_q, targets)
        self._step_optimizer(loss, error_label="DQN")
        self._sync_target_if_due()
        return float(loss.item())


class DoubleDQNAgent(DQNAgent):
    """Double Deep Q-Network agent (Van Hasselt et al., 2016).

    Decouples greedy action selection (online network ``theta``) from target
    evaluation (target network ``theta^-``) to mitigate maximization bias:

        ``a* = argmax_a Q_theta(s_{t+1}, a)``
        ``y_t = r_t + gamma * (1 - d_t) * Q_{theta^-}(s_{t+1}, a*)``
    """

    def next_q_values(self, next_states: torch.Tensor) -> torch.Tensor:
        """Evaluate ``Q_{theta^-}(s_{t+1}, argmax_a Q_theta(s_{t+1}, a))``."""
        next_actions = self.q_network(next_states).argmax(dim=1, keepdim=True)
        return self.target_network(next_states).gather(1, next_actions).squeeze(1)

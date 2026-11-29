"""Non-learning static, stochastic, and causal quantitative baseline policies."""

from __future__ import annotations

from collections import deque
from collections.abc import Sequence

import numpy as np

from src.rl_trading.config import POSITIONS
from src.rl_trading.io import require


def _resolve_action_index(
    target_position: float,
    positions: Sequence[float] | None,
) -> int:
    """Resolve the discrete action index corresponding to ``target_position``."""
    active = list(POSITIONS if positions is None else positions)
    require(
        target_position in active,
        f"Position {target_position} is not present in action space {active}",
    )
    return active.index(target_position)


class RandomAgent:
    """Uniformly random baseline over the discrete action space."""

    def __init__(self, n_actions: int = 5, seed: int = 42) -> None:
        """Initialize random action sampler.

        Args:
            n_actions: Number of discrete actions.
            seed: Random seed for deterministic replay.
        """
        require(n_actions >= 1, "n_actions must be >= 1")
        self.n_actions = n_actions
        self.rng = np.random.default_rng(seed)

    def choose_action_eval(self, state: np.ndarray) -> int:
        """Sample a uniformly random action index in ``[0, n_actions)``."""
        return int(self.rng.integers(self.n_actions))


class _FixedPositionAgent:
    """Base class for constant-exposure reference policies."""

    def __init__(
        self,
        target_position: float,
        positions: Sequence[float] | None = None,
    ) -> None:
        self.target_position = float(target_position)
        self.action_index = _resolve_action_index(target_position, positions)

    def choose_action_eval(self, state: np.ndarray) -> int:
        """Return the constant action index regardless of market state."""
        return self.action_index


class BuyAndHoldAgent(_FixedPositionAgent):
    """Constant unleveraged long (``+1.0x``) market benchmark."""

    def __init__(self, positions: Sequence[float] | None = None) -> None:
        super().__init__(target_position=1, positions=positions)


class CashAgent(_FixedPositionAgent):
    """Constant flat / zero-exposure (``0.0x``) cash benchmark."""

    def __init__(self, positions: Sequence[float] | None = None) -> None:
        super().__init__(target_position=0, positions=positions)


class ShortAgent(_FixedPositionAgent):
    """Constant unleveraged short (``-1.0x``) directional benchmark."""

    def __init__(self, positions: Sequence[float] | None = None) -> None:
        super().__init__(target_position=-1, positions=positions)


class EMACrossoverAgent:
    """Strictly causal online Exponential Moving Average crossover baseline.

    Reconstructs a normalized price index purely from the sequential hourly
    return feature ``state[return_index]`` observed up to time ``t``, updates
    fast and slow EMAs with smoothing factors ``2 / (span + 1)``, and allocates:

    - ``long_position`` when ``EMA_fast > EMA_slow``
    - ``short_position`` when ``EMA_fast < EMA_slow``
    - ``0`` (cash) during tie or before the first price move.
    """

    def __init__(
        self,
        fast_span: int = 12,
        slow_span: int = 48,
        *,
        positions: Sequence[float] | None = None,
        return_index: int = 0,
        long_position: float = 1,
        short_position: float = -1,
    ) -> None:
        """Configure EMA spans and target exposure actions.

        Args:
            fast_span: Short EMA window in hours (must satisfy ``0 < fast < slow``).
            slow_span: Long EMA window in hours.
            positions: Discrete action space; defaults to :data:`POSITIONS`.
            return_index: Index of the 1h return feature in the observation vector.
            long_position: Exposure chosen on bullish crossover (default ``+1``).
            short_position: Exposure chosen on bearish crossover (default ``-1``).
        """
        require(fast_span >= 1, "fast_span must be >= 1")
        require(slow_span > fast_span, "slow_span must exceed fast_span")
        require(return_index >= 0, "return_index must be non-negative")

        self.fast_span = fast_span
        self.slow_span = slow_span
        self.alpha_fast = 2.0 / (fast_span + 1.0)
        self.alpha_slow = 2.0 / (slow_span + 1.0)
        self.return_index = return_index

        self.long_action = _resolve_action_index(long_position, positions)
        self.short_action = _resolve_action_index(short_position, positions)
        self.cash_action = _resolve_action_index(0, positions)

        self._price = 1.0
        self._ema_fast = 1.0
        self._ema_slow = 1.0
        self._steps = 0

    def reset(self) -> None:
        """Reset internal causal EMA state at the start of a new episode."""
        self._price = 1.0
        self._ema_fast = 1.0
        self._ema_slow = 1.0
        self._steps = 0

    def choose_action_eval(self, state: np.ndarray) -> int:
        """Update causal EMAs with the latest return observation and pick exposure."""
        ret = float(state[self.return_index])
        if np.isfinite(ret):
            self._price *= max(1e-6, 1.0 + ret)

        self._ema_fast = (
            self.alpha_fast * self._price + (1.0 - self.alpha_fast) * self._ema_fast
        )
        self._ema_slow = (
            self.alpha_slow * self._price + (1.0 - self.alpha_slow) * self._ema_slow
        )
        self._steps += 1

        if self._ema_fast > self._ema_slow:
            return self.long_action
        if self._ema_fast < self._ema_slow:
            return self.short_action
        return self.cash_action


class MomentumSignAgent:
    """Strictly causal rolling-return momentum sign baseline.

    Either reads a precomputed causal momentum feature at ``momentum_index`` or
    compounds the last ``lookback`` observed 1h returns ``state[return_index]``.
    Allocates ``long_position`` when momentum exceeds ``+threshold``,
    ``short_position`` when below ``-threshold``, and ``0`` (cash) otherwise.
    """

    def __init__(
        self,
        lookback: int = 24,
        threshold: float = 0.0,
        *,
        positions: Sequence[float] | None = None,
        return_index: int = 0,
        momentum_index: int | None = None,
        long_position: float = 1,
        short_position: float = -1,
    ) -> None:
        """Configure rolling momentum horizon, dead-zone threshold, and actions.

        Args:
            lookback: Rolling return window in hours when ``momentum_index`` is None.
            threshold: Non-negative dead-zone threshold filtering weak signals.
            positions: Discrete action space; defaults to :data:`POSITIONS`.
            return_index: Observation index of the 1h return feature.
            momentum_index: Optional observation index of a precomputed causal
                momentum feature (e.g., index 6 for 24h momentum).
            long_position: Target exposure on positive momentum signal.
            short_position: Target exposure on negative momentum signal.
        """
        require(lookback >= 1, "lookback must be >= 1")
        require(
            np.isfinite(threshold) and threshold >= 0.0,
            "threshold must be finite and non-negative",
        )
        require(return_index >= 0, "return_index must be non-negative")
        if momentum_index is not None:
            require(momentum_index >= 0, "momentum_index must be non-negative")

        self.lookback = lookback
        self.threshold = float(threshold)
        self.return_index = return_index
        self.momentum_index = momentum_index

        self.long_action = _resolve_action_index(long_position, positions)
        self.short_action = _resolve_action_index(short_position, positions)
        self.cash_action = _resolve_action_index(0, positions)

        self._window: deque[float] = deque(maxlen=lookback)

    def reset(self) -> None:
        """Clear the rolling return buffer between episodes."""
        self._window.clear()

    def choose_action_eval(self, state: np.ndarray) -> int:
        """Evaluate causal momentum signal and return the target action index."""
        if self.momentum_index is not None:
            signal = float(state[self.momentum_index])
        else:
            ret = float(state[self.return_index])
            self._window.append(ret if np.isfinite(ret) else 0.0)
            signal = float(
                np.prod(1.0 + np.asarray(self._window, dtype=np.float64)) - 1.0
            )

        if not np.isfinite(signal):
            return self.cash_action
        if signal > self.threshold:
            return self.long_action
        if signal < -self.threshold:
            return self.short_action
        return self.cash_action

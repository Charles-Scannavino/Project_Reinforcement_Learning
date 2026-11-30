"""Trading environments for expanding-window training and internal validation.

Preserves exact historical E1-E11 MDP dynamics by default (``positions=[-1, 0,
0.5, 1, 2]``, ``trading_fees=0.0001`` (1 bps), ``borrow_interest_rate=3e-6`` per
hour, ``initial_position=0``, log-return reward ``log(V_t / V_{t-1})``).

Opt-in V2 capabilities:
- ``feature_set="normalized"``: strictly causal log-spread + realized volatility
  features from :func:`compute_log_spread_features`.
- ``normalize_obs=True``: train-only :class:`CausalObservationNormalizer`
  standardization clipped to ``[-5, 5]`` with zero validation look-ahead.
- ``initial_position="random"``: randomized starting exposure matching official eval.
- ``reward_mode="risk_adjusted"``, ``reward_scale``, and ``ruin_penalty``:
  asymmetric downside risk penalty, reward scaling, and explicit ruin penalty on
  liquidation (``gym-trading-env==0.3.5`` skips ``reward_function`` on ``done=True``).
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from typing import Any

import gym_trading_env  # noqa: F401
import gymnasium as gym
import numpy as np
import pandas as pd

from src.prepare_features import E12_FEATURE_SETS
from src.rl_trading.config import (
    BORROW_INTEREST_RATE,
    FINAL_TRAIN_END_EXCLUSIVE,
    FINAL_TRAIN_OBSERVATIONS,
    POSITIONS,
    PROCESSED,
    TRADING_FEES,
    TRAIN_START,
)
from src.rl_trading.config import ROOT as ROOT
from src.rl_trading.config import WINDOWS as _WINDOW_SPECS
from src.rl_trading.io import require
from src.rl_trading.preprocessing import (
    CausalObservationNormalizer,
    compute_log_spread_features,
)

# Historical module-level alias kept for compatibility with existing scripts and tests.
DATA = PROCESSED

DATASETS: dict[str, str] = {
    "train": "train_inner.pkl",
    "validation": "validation.pkl",
}

WINDOWS: dict[str, tuple[str, str]] = {
    name: (spec.validation_start, spec.validation_end_exclusive)
    for name, spec in _WINDOW_SPECS.items()
}

SUPPORTED_FEATURE_SETS: tuple[str, ...] = (
    "base",
    "momentum",
    "normalized",
    *E12_FEATURE_SETS,
)
SUPPORTED_REWARD_MODES: tuple[str, ...] = ("raw", "risk_adjusted")


class _RuinPenaltyWrapper(gym.Wrapper):
    """Apply an explicit terminal penalty when portfolio liquidation ends an episode.

    ``gym-trading-env==0.3.5`` short-circuits ``reward_function`` and emits ``0.0``
    whenever ``portfolio_value <= 0`` (``terminated=True``). Wrapping ``step()``
    ensures the liquidation signal actually reaches the Q-learning Bellman target.
    """

    def __init__(self, env: gym.Env, ruin_penalty: float) -> None:
        super().__init__(env)
        self.ruin_penalty = float(ruin_penalty)

    def step(self, action: Any) -> tuple[Any, float, bool, bool, dict[str, Any]]:
        obs, reward, terminated, truncated, info = self.env.step(action)
        if terminated:
            reward = float(reward) - self.ruin_penalty
        return obs, float(reward), terminated, truncated, info


def validate_positions(positions: Sequence[float | str] | None = None) -> list[float]:
    """Return a finite ascending action set in ``[-1, 2]`` containing 0 and 1."""
    values = POSITIONS.copy() if positions is None else [float(p) for p in positions]
    if (
        len(values) < 2
        or not np.isfinite(values).all()
        or any(p < -1 or p > 2 for p in values)
        or values != sorted(set(values))
        or 0 not in values
        or 1 not in values
    ):
        raise ValueError("Invalid positions")
    return values


def _validate_initial_position(
    initial_position: float | str,
    positions: Sequence[float],
) -> float | str:
    """Validate that ``initial_position`` is ``'random'`` or in ``positions``."""
    if initial_position == "random":
        return "random"
    try:
        numeric = float(initial_position)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"Invalid initial position: {initial_position!r}") from exc
    if numeric not in positions:
        raise ValueError(
            f"Invalid initial position {numeric}; "
            f"must be 'random' or in {list(positions)}"
        )
    return 0 if numeric == 0.0 else numeric


def window_dates(window: str) -> dict[str, str]:
    """Return chronological train/validation date bounds for an expanding window."""
    if window not in WINDOWS:
        raise ValueError(f"Unsupported window: {window}")

    start, end = WINDOWS[window]
    return {
        "train_start": TRAIN_START,
        "train_end_exclusive": start,
        "validation_start": start,
        "validation_end_exclusive": end,
    }


def prepare_env_data(frame: pd.DataFrame) -> pd.DataFrame:
    """Strip UTC timezone metadata as required by ``gym-trading-env==0.3.5``."""
    copy = frame.copy()
    copy.index = pd.to_datetime(copy.index, utc=True).tz_localize(None)
    if "date_close" in copy.columns:
        copy["date_close"] = pd.to_datetime(
            copy["date_close"], utc=True
        ).dt.tz_localize(None)
    return copy


def _load_base_window_frame(split: str, window: str) -> pd.DataFrame:
    """Load the chronological base DataFrame for ``(split, window)``."""
    dates = window_dates(window)
    start, end = (
        (dates["train_start"], dates["train_end_exclusive"])
        if split == "train"
        else (dates["validation_start"], dates["validation_end_exclusive"])
    )
    expected = pd.date_range(start, end, freq="h", tz="UTC", inclusive="left")

    filename = DATASETS[split] if window == "V4" else "train.pkl"
    path = DATA / filename
    if not path.is_file():
        raise FileNotFoundError(path)

    frame = pd.read_pickle(path)
    if window != "V4":
        frame = frame.loc[
            (frame.index >= expected[0]) & (frame.index <= expected[-1])
        ].copy()

    if not frame.index.equals(expected):
        raise ValueError(f"Invalid chronology: {window}/{split}")
    return frame


def _load_e12_window_frame(
    split: str,
    feature_set: str,
    window: str,
) -> pd.DataFrame:
    """Load historical E12 features with strict chronology."""
    dates = window_dates(window)

    start, end = (
        (dates["train_start"], dates["train_end_exclusive"])
        if split == "train"
        else (
            dates["validation_start"],
            dates["validation_end_exclusive"],
        )
    )

    expected = pd.date_range(
        start,
        end,
        freq="h",
        tz="UTC",
        inclusive="left",
    )

    path = DATA / f"train_{feature_set}.pkl"

    if not path.is_file():
        raise FileNotFoundError(path)

    frame = pd.read_pickle(path)

    frame = frame.loc[
        (frame.index >= expected[0]) & (frame.index <= expected[-1])
    ].copy()

    if not frame.index.equals(expected):
        raise ValueError(f"Invalid chronology: {window}/{split}")

    return frame


def load_window_data(
    split: str,
    feature_set: str = "base",
    window: str = "V4",
) -> pd.DataFrame:
    """Load a validated train or validation split for an expanding window.

    Args:
        split: ``"train"`` or ``"validation"`` (official ``"evaluation"`` is blocked).
        feature_set: ``"base"`` (5 features), ``"momentum"`` (8 features, V4 only),
            or ``"normalized"`` (7 causal log-spread + realized volatility features).
        window: Expanding chronological window identifier in ``V1..V4``.

    Returns:
        Chronologically verified DataFrame ready for ``TradingEnv``.
    """
    if split not in DATASETS:
        raise ValueError(f"Unsupported dataset: {split}")
    if feature_set not in SUPPORTED_FEATURE_SETS:
        raise ValueError(f"Unsupported feature set: {feature_set}")

    dates = window_dates(window)
    if window != "V4" and feature_set == "momentum":
        raise ValueError("Additional windows support base features only")

    if feature_set in E12_FEATURE_SETS:
        return _load_e12_window_frame(split, feature_set, window)

    if feature_set == "base":
        return _load_base_window_frame(split, window)

    if feature_set == "momentum":
        start, end = (
            (dates["train_start"], dates["train_end_exclusive"])
            if split == "train"
            else (dates["validation_start"], dates["validation_end_exclusive"])
        )
        expected = pd.date_range(start, end, freq="h", tz="UTC", inclusive="left")
        filename = DATASETS[split].replace(".pkl", "_momentum.pkl")
        path = DATA / filename
        if not path.is_file():
            raise FileNotFoundError(path)
        frame = pd.read_pickle(path)
        if not frame.index.equals(expected):
            raise ValueError(f"Invalid chronology: {window}/{split}")
        return frame

    # feature_set == "normalized": compute causal log-spread + volatility features.
    if split == "train":
        raw_train = _load_base_window_frame("train", window)
        return compute_log_spread_features(raw_train)

    # Concatenate causal train history before validation so 168h rolling windows
    # have full warm-up without any future leakage.
    raw_train = _load_base_window_frame("train", window)
    raw_val = _load_base_window_frame("validation", window)
    combined = pd.concat([raw_train, raw_val])
    featured = compute_log_spread_features(combined)
    return featured.loc[raw_val.index].copy()


def load_final_train_data() -> pd.DataFrame:
    """Load and validate the complete 12-month (8760h) final training dataset."""
    frame = pd.read_pickle(DATA / "train.pkl")
    expected = pd.date_range(
        TRAIN_START,
        FINAL_TRAIN_END_EXCLUSIVE,
        freq="h",
        tz="UTC",
        inclusive="left",
    )
    if not frame.index.equals(expected):
        raise ValueError("Invalid final training chronology")
    if len(frame) != FINAL_TRAIN_OBSERVATIONS:
        raise ValueError("Invalid final training size")
    return frame


def _build_reward_function(
    reward_mode: str,
    reward_scale: float,
) -> Callable[[Any], float]:
    """Construct an hourly reward function for ``TradingEnv``."""
    require(
        reward_mode in SUPPORTED_REWARD_MODES,
        f"Unsupported reward_mode: {reward_mode}",
    )
    require(
        np.isfinite(reward_scale) and reward_scale > 0.0,
        "reward_scale must be finite and positive",
    )

    def reward_fn(history: Any) -> float:
        log_ret = float(
            np.log(
                history["portfolio_valuation", -1] / history["portfolio_valuation", -2]
            )
        )
        if reward_mode == "risk_adjusted":
            # Asymmetric downside risk penalty: penalizes negative log-returns 1.5x.
            shaped = log_ret - 0.5 * abs(min(0.0, log_ret))
        else:
            shaped = log_ret
        return shaped * reward_scale

    return reward_fn


def _apply_causal_normalization(
    frame: pd.DataFrame,
    *,
    feature_set: str,
    window: str,
    normalizer: CausalObservationNormalizer | None,
) -> tuple[pd.DataFrame, CausalObservationNormalizer]:
    """Standardize static ``feature_*`` columns using train-split statistics only."""
    feature_cols = [col for col in frame.columns if col.startswith("feature_")]
    require(len(feature_cols) >= 1, "No feature_* columns found for normalization")

    if normalizer is None:
        train_frame = load_window_data("train", feature_set=feature_set, window=window)
        active_normalizer = CausalObservationNormalizer().fit(
            train_frame[feature_cols].to_numpy(dtype=np.float64)
        )
    else:
        active_normalizer = normalizer

    normalized = frame.copy()
    normalized[feature_cols] = active_normalizer.transform(
        normalized[feature_cols].to_numpy(dtype=np.float64)
    )
    return normalized, active_normalizer


def make_final_train_env() -> gym.Env:
    """Create the official 12-month final training environment with frozen defaults."""
    return _make_env(load_final_train_data())


def make_env(
    split: str,
    feature_set: str = "base",
    window: str = "V4",
    positions: Sequence[float] | None = None,
    *,
    initial_position: float | str = 0,
    reward_mode: str = "raw",
    reward_scale: float = 1.0,
    ruin_penalty: float = 0.0,
    normalize_obs: bool = False,
    normalizer: CausalObservationNormalizer | None = None,
) -> gym.Env:
    """Create a validated ``TradingEnv`` for train or internal validation splits.

    When called with default V2 arguments, behavior is bit-identical to historical
    E1-E11 experiments.
    """
    frame = load_window_data(split, feature_set=feature_set, window=window)
    fitted_normalizer: CausalObservationNormalizer | None = None

    if normalize_obs:
        frame, fitted_normalizer = _apply_causal_normalization(
            frame,
            feature_set=feature_set,
            window=window,
            normalizer=normalizer,
        )

    env = _make_env(
        frame,
        positions=positions,
        initial_position=initial_position,
        reward_mode=reward_mode,
        reward_scale=reward_scale,
        ruin_penalty=ruin_penalty,
    )
    if fitted_normalizer is not None:
        env.unwrapped.observation_normalizer = fitted_normalizer
    return env


def _make_env(
    frame: pd.DataFrame,
    positions: Sequence[float] | None = None,
    *,
    initial_position: float | str = 0,
    reward_mode: str = "raw",
    reward_scale: float = 1.0,
    ruin_penalty: float = 0.0,
) -> gym.Env:
    """Instantiate ``gym-trading-env`` with validated MDP parameters."""
    active_positions = validate_positions(positions)
    active_init_pos = _validate_initial_position(initial_position, active_positions)
    require(
        np.isfinite(ruin_penalty) and ruin_penalty >= 0.0,
        "ruin_penalty must be finite and non-negative",
    )

    extra_kwargs: dict[str, Any] = {}
    if reward_mode != "raw" or reward_scale != 1.0:
        extra_kwargs["reward_function"] = _build_reward_function(
            reward_mode, reward_scale
        )

    env: gym.Env = gym.make(
        "TradingEnv",
        name="BTCUSD",
        df=prepare_env_data(frame),
        positions=active_positions,
        trading_fees=TRADING_FEES,
        borrow_interest_rate=BORROW_INTEREST_RATE,
        initial_position=active_init_pos,
        verbose=0,
        **extra_kwargs,
    )
    if ruin_penalty > 0.0:
        env = _RuinPenaltyWrapper(env, ruin_penalty=ruin_penalty)
    return env

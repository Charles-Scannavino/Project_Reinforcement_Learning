"""Causal stationary feature engineering and leakage-free observation scaling."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

import numpy as np
import pandas as pd

from src.rl_trading.io import require

OHLCV_COLUMNS: tuple[str, ...] = ("open", "high", "low", "close", "volume")

LOG_SPREAD_FEATURES: tuple[str, ...] = (
    "feature_close",
    "feature_open",
    "feature_high",
    "feature_low",
    "feature_volume",
    "feature_volatility_24h",
    "feature_volatility_168h",
)


def compute_log_spread_features(df: pd.DataFrame) -> pd.DataFrame:
    """Build strictly causal, stationary log-spread and volatility features.

    Every feature at timestamp ``t`` depends exclusively on OHLCV candles at
    timestamps ``<= t`` (zero look-ahead leakage):

    - ``feature_close``: ``log(close_t / close_{t-1})`` (1h log-return)
    - ``feature_open``: ``log(open_t / close_t)`` (intrabar open-to-close spread)
    - ``feature_high``: ``log(high_t / close_t)`` (upper wick spread >= 0)
    - ``feature_low``: ``log(low_t / close_t)`` (lower wick spread <= 0)
    - ``feature_volume``: ``log1p(volume_t / max(volume_{t-167..t}))``
    - ``feature_volatility_24h``: 24h rolling std of 1h log-returns
    - ``feature_volatility_168h``: 168h rolling std of 1h log-returns

    Args:
        df: Chronologically ordered OHLCV DataFrame containing ``open``, ``high``,
            ``low``, ``close``, and ``volume``.

    Returns:
        Copy of ``df`` with any existing ``feature_*`` columns replaced by the
        7 stationary causal features in :data:`LOG_SPREAD_FEATURES`.

    Raises:
        ValueError: If required OHLCV columns are missing, non-finite, or invalid.
    """
    missing = [col for col in OHLCV_COLUMNS if col not in df.columns]
    require(not missing, f"Missing required OHLCV columns: {missing}")
    require(not df.empty, "Input OHLCV DataFrame is empty")

    ohlcv = df[list(OHLCV_COLUMNS)].to_numpy(dtype=np.float64)
    require(bool(np.isfinite(ohlcv).all()), "Non-finite OHLCV values")
    require(
        bool((df[["open", "high", "low", "close"]].to_numpy() > 0).all()),
        "OHLC prices must be strictly positive",
    )
    require(
        bool((df["volume"].to_numpy() >= 0).all()),
        "Volume must be non-negative",
    )

    close = df["close"].astype(np.float64)
    volume = df["volume"].astype(np.float64)

    log_return = np.log(close / close.shift(1))
    rolling_vol_max = volume.rolling(168, min_periods=1).max()
    volume_ratio = np.where(rolling_vol_max > 0.0, volume / rolling_vol_max, 0.0)

    vol_24h = log_return.rolling(24, min_periods=2).std(ddof=1).fillna(0.0)
    vol_168h = log_return.rolling(168, min_periods=2).std(ddof=1).fillna(0.0)

    keep_cols = [col for col in df.columns if not col.startswith("feature_")]
    result = df[keep_cols].copy()
    result["feature_close"] = log_return.fillna(0.0)
    result["feature_open"] = np.log(df["open"].astype(np.float64) / close)
    result["feature_high"] = np.log(df["high"].astype(np.float64) / close)
    result["feature_low"] = np.log(df["low"].astype(np.float64) / close)
    result["feature_volume"] = np.log1p(volume_ratio)
    result["feature_volatility_24h"] = vol_24h
    result["feature_volatility_168h"] = vol_168h

    return result


class CausalObservationNormalizer:
    """Z-score observation normalizer fit strictly on training data with clipping.

    Transforms each feature via ``clip((x - mean_train) / std_train, -clip, clip)``.
    Near-constant features (``std < eps``) use a denominator of ``1.0`` so small
    out-of-sample drifts do not amplify noise into saturated clip bounds.
    """

    def __init__(self, clip: float = 5.0, eps: float = 1e-8) -> None:
        """Initialize normalizer hyperparameters.

        Args:
            clip: Symmetric clipping bound applied to standardized values.
            eps: Minimum standard-deviation threshold below which scale is set to 1.0.
        """
        require(np.isfinite(clip) and clip > 0, "clip must be finite and positive")
        require(np.isfinite(eps) and eps > 0, "eps must be finite and positive")
        self.clip = float(clip)
        self.eps = float(eps)
        self.mean_: np.ndarray | None = None
        self.std_: np.ndarray | None = None

    @property
    def is_fitted(self) -> bool:
        """Return whether training statistics have been fitted."""
        return self.mean_ is not None and self.std_ is not None

    def fit(self, train_array: np.ndarray) -> CausalObservationNormalizer:
        """Estimate feature mean and standard deviation strictly from training data.

        Args:
            train_array: 2D array of shape ``(n_samples, n_features)`` from the
                training split only.

        Returns:
            The fitted normalizer instance.
        """
        arr = np.asarray(train_array, dtype=np.float64)
        require(arr.ndim == 2, f"Expected 2D train array, got shape {arr.shape}")
        require(arr.shape[0] >= 2, "Need at least 2 training samples to fit normalizer")
        require(arr.shape[1] >= 1, "Feature dimension must be >= 1")
        require(bool(np.isfinite(arr).all()), "Training array contains non-finite data")

        mean = arr.mean(axis=0)
        std = arr.std(axis=0, ddof=0)
        safe_std = np.where(std < self.eps, 1.0, std)

        self.mean_ = mean
        self.std_ = safe_std
        return self

    def transform(self, obs: np.ndarray) -> np.ndarray:
        """Standardize and clip an observation vector or batch using train statistics.

        Args:
            obs: 1D vector ``(n_features,)`` or 2D batch ``(n_samples, n_features)``.

        Returns:
            Clipped ``float32`` array with the same shape as ``obs``.

        Raises:
            RuntimeError: If called before :meth:`fit`.
            ValueError: If dimensionality or feature count does not match, or values
                are non-finite.
        """
        if self.mean_ is None or self.std_ is None:
            raise RuntimeError(
                "CausalObservationNormalizer must be fitted before transform"
            )

        arr = np.asarray(obs, dtype=np.float64)
        require(arr.ndim in (1, 2), f"Expected 1D or 2D obs, got shape {arr.shape}")
        require(
            arr.shape[-1] == len(self.mean_),
            f"Expected {len(self.mean_)} features, got {arr.shape[-1]}",
        )
        require(bool(np.isfinite(arr).all()), "Observation contains non-finite values")

        standardized = (arr - self.mean_) / self.std_
        clipped = np.clip(standardized, -self.clip, self.clip)
        return clipped.astype(np.float32)

    def fit_transform(self, train_array: np.ndarray) -> np.ndarray:
        """Fit on ``train_array`` and return the standardized training matrix."""
        return self.fit(train_array).transform(train_array)

    def to_dict(self) -> dict[str, Any]:
        """Serialize fitted statistics and hyperparameters to a JSON-safe dict."""
        if self.mean_ is None or self.std_ is None:
            raise RuntimeError(
                "Cannot serialize an unfitted CausalObservationNormalizer"
            )
        return {
            "clip": self.clip,
            "eps": self.eps,
            "mean": self.mean_.tolist(),
            "std": self.std_.tolist(),
        }

    @classmethod
    def from_dict(cls, payload: Mapping[str, Any]) -> CausalObservationNormalizer:
        """Reconstruct a fitted normalizer from a :meth:`to_dict` payload."""
        mean = np.asarray(payload["mean"], dtype=np.float64)
        std = np.asarray(payload["std"], dtype=np.float64)
        require(
            mean.ndim == 1 and std.shape == mean.shape and len(mean) >= 1,
            "Invalid normalizer statistics shapes",
        )
        require(
            bool(np.isfinite(mean).all() and np.isfinite(std).all()),
            "Non-finite normalizer statistics",
        )
        require(bool((std > 0).all()), "Normalizer std values must be positive")

        instance = cls(
            clip=float(payload.get("clip", 5.0)),
            eps=float(payload.get("eps", 1e-8)),
        )
        instance.mean_ = mean
        instance.std_ = std
        return instance

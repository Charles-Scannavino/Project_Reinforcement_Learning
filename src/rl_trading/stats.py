"""SciPy-free quantitative risk metrics and statistical inference utilities."""

from __future__ import annotations

import math
from collections.abc import Callable, Sequence
from statistics import NormalDist
from typing import Any

import numpy as np

from src.rl_trading.io import require

HOURS_PER_YEAR: int = 8760
_EULER_MASCHERONI: float = 0.5772156649015329
_STD_NORMAL = NormalDist(0.0, 1.0)
_EXACT_WILCOXON_MAX_N = 20


def _to_finite_1d(values: Sequence[float] | np.ndarray, name: str) -> np.ndarray:
    """Convert input to a 1D float64 NumPy array and verify all entries are finite."""
    arr = np.asarray(values, dtype=np.float64)
    require(arr.ndim == 1, f"{name} must be 1-dimensional, got shape {arr.shape}")
    require(bool(np.isfinite(arr).all()), f"{name} contains non-finite values")
    return arr


def annualized_sharpe(
    hourly_returns: Sequence[float] | np.ndarray,
    periods_per_year: int = HOURS_PER_YEAR,
    risk_free_rate: float = 0.0,
) -> float:
    """Compute the annualized Sharpe ratio from periodic simple returns.

    Formula:
        ``SR_ann = mean(r_t - rf_h) / std(r_t, ddof=1) * sqrt(periods_per_year)``

    Returns ``NaN`` when fewer than 2 observations exist or return volatility is zero.

    Args:
        hourly_returns: Sequence of periodic simple returns (e.g., hourly).
        periods_per_year: Number of return periods per year (8760 for 1h crypto).
        risk_free_rate: Annualized risk-free rate (default ``0.0``).

    Returns:
        Annualized Sharpe ratio, or ``float("nan")`` if undefined.
    """
    require(periods_per_year > 0, "periods_per_year must be positive")
    returns = _to_finite_1d(hourly_returns, "hourly_returns")
    if len(returns) < 2:
        return float("nan")

    excess = returns - (risk_free_rate / periods_per_year)
    vol = float(np.std(excess, ddof=1))
    if not np.isfinite(vol) or vol <= 0.0:
        return float("nan")

    return float(np.mean(excess) / vol * math.sqrt(periods_per_year))


def annualized_sortino(
    hourly_returns: Sequence[float] | np.ndarray,
    periods_per_year: int = HOURS_PER_YEAR,
    target_return: float = 0.0,
) -> float:
    """Compute the annualized Sortino ratio using downside semi-deviation.

    Formula:
        ``DD = sqrt(mean(min(r_t - target_per_period, 0)^2))``
        ``Sortino_ann = mean(r_t - target_per_period) / DD * sqrt(periods_per_year)``

    Returns ``NaN`` when fewer than 2 observations exist or downside deviation is zero.

    Args:
        hourly_returns: Sequence of periodic simple returns.
        periods_per_year: Number of return periods per year (8760 for 1h crypto).
        target_return: Annualized minimum acceptable return (default ``0.0``).

    Returns:
        Annualized Sortino ratio, or ``float("nan")`` if undefined.
    """
    require(periods_per_year > 0, "periods_per_year must be positive")
    returns = _to_finite_1d(hourly_returns, "hourly_returns")
    if len(returns) < 2:
        return float("nan")

    excess = returns - (target_return / periods_per_year)
    downside = np.minimum(excess, 0.0)
    downside_dev = float(np.sqrt(np.mean(downside * downside)))
    if not np.isfinite(downside_dev) or downside_dev <= 0.0:
        return float("nan")

    return float(np.mean(excess) / downside_dev * math.sqrt(periods_per_year))


def max_drawdown(valuations: Sequence[float] | np.ndarray) -> float:
    """Compute peak-to-trough maximum drawdown as a non-negative fraction in ``[0, 1]``.

    Args:
        valuations: Strictly positive equity curve of length >= 2.

    Returns:
        Maximum relative drawdown ``max_t (1 - V_t / max_{s <= t} V_s)``.

    Raises:
        ValueError: If fewer than 2 valuations are provided or any value is ``<= 0``.
    """
    vals = _to_finite_1d(valuations, "valuations")
    require(len(vals) >= 2, "Need at least 2 valuations to compute max_drawdown")
    require(bool((vals > 0.0).all()), "Valuations must be strictly positive")

    peaks = np.maximum.accumulate(vals)
    drawdowns = 1.0 - vals / peaks
    return float(np.max(drawdowns))


def calmar_ratio(
    valuations: Sequence[float] | np.ndarray,
    periods_per_year: int = HOURS_PER_YEAR,
) -> float:
    """Compute the Calmar ratio (annualized compound return divided by max drawdown).

    Args:
        valuations: Strictly positive equity curve of length >= 2.
        periods_per_year: Number of return steps per year (8760 for 1h crypto).

    Returns:
        Calmar ratio, or ``float("nan")`` if maximum drawdown is zero.
    """
    require(periods_per_year > 0, "periods_per_year must be positive")
    vals = _to_finite_1d(valuations, "valuations")
    mdd = max_drawdown(vals)
    if mdd <= 0.0:
        return float("nan")

    n_periods = len(vals) - 1
    cagr = (vals[-1] / vals[0]) ** (periods_per_year / n_periods) - 1.0
    return float(cagr / mdd)


def _rankdata_average(values: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Assign 1-based midranks (average rank for ties) and return tie group counts."""
    n = len(values)
    order = np.argsort(values, kind="mergesort")
    sorted_vals = values[order]

    ranks_sorted = np.empty(n, dtype=np.float64)
    tie_counts: list[int] = []

    i = 0
    while i < n:
        j = i + 1
        while j < n and sorted_vals[j] == sorted_vals[i]:
            j += 1
        avg_rank = 0.5 * ((i + 1) + j)
        ranks_sorted[i:j] = avg_rank
        if j - i > 1:
            tie_counts.append(j - i)
        i = j

    ranks = np.empty(n, dtype=np.float64)
    ranks[order] = ranks_sorted
    return ranks, np.asarray(tie_counts, dtype=np.float64)


def _wilcoxon_exact_two_sided_p(statistic: float, n_nonzero: int) -> float:
    """Compute exact two-sided Wilcoxon signed-rank p-value via subset-sum DP."""
    max_sum = n_nonzero * (n_nonzero + 1) // 2
    counts = np.zeros(max_sum + 1, dtype=np.int64)
    counts[0] = 1
    for rank in range(1, n_nonzero + 1):
        counts[rank:] += counts[:-rank]

    stat_int = round(statistic)
    tail_count = int(counts[: stat_int + 1].sum())
    return float(min(1.0, 2.0 * tail_count / (1 << n_nonzero)))


def paired_wilcoxon_test(
    a: Sequence[float] | np.ndarray,
    b: Sequence[float] | np.ndarray,
) -> dict[str, Any]:
    """Two-sided paired Wilcoxon signed-rank test without SciPy dependency.

    Uses exact subset-sum dynamic programming when ``n_nonzero <= 20`` with no ties,
    and falls back to the continuity- and tie-corrected normal approximation
    otherwise.

    Args:
        a: First paired sample.
        b: Second paired sample of equal length.

    Returns:
        Dictionary with keys ``statistic`` (``min(W+, W-)``), ``w_plus``,
        ``w_minus``, ``p_value``, ``n_nonzero``, and ``method``
        (``"exact"`` or ``"normal"``).
    """
    arr_a = _to_finite_1d(a, "a")
    arr_b = _to_finite_1d(b, "b")
    require(len(arr_a) == len(arr_b), "Paired samples must have equal length")
    require(len(arr_a) >= 1, "Paired samples must be non-empty")

    diffs = arr_a - arr_b
    nonzero = diffs[diffs != 0.0]
    n_nz = len(nonzero)
    if n_nz == 0:
        return {
            "statistic": 0.0,
            "w_plus": 0.0,
            "w_minus": 0.0,
            "p_value": 1.0,
            "n_nonzero": 0,
            "method": "exact",
        }

    ranks, tie_counts = _rankdata_average(np.abs(nonzero))
    w_plus = float(ranks[nonzero > 0.0].sum())
    w_minus = float(ranks[nonzero < 0.0].sum())
    statistic = min(w_plus, w_minus)

    if n_nz <= _EXACT_WILCOXON_MAX_N and len(tie_counts) == 0:
        p_value = _wilcoxon_exact_two_sided_p(statistic, n_nz)
        method = "exact"
    else:
        mean_w = n_nz * (n_nz + 1) / 4.0
        tie_correction = float(np.sum(tie_counts * (tie_counts**2 - 1.0)) / 48.0)
        var_w = n_nz * (n_nz + 1) * (2 * n_nz + 1) / 24.0 - tie_correction
        if var_w <= 0.0:
            p_value = 1.0
        else:
            z_stat = max(0.0, abs(w_plus - mean_w) - 0.5) / math.sqrt(var_w)
            p_value = float(math.erfc(z_stat / math.sqrt(2.0)))
        method = "normal"

    return {
        "statistic": float(statistic),
        "w_plus": w_plus,
        "w_minus": w_minus,
        "p_value": float(p_value),
        "n_nonzero": int(n_nz),
        "method": method,
    }


def block_bootstrap_ci(
    series: Sequence[float] | np.ndarray,
    n_resamples: int = 2000,
    block_size: int = 24,
    alpha: float = 0.05,
    seed: int = 42,
    stat_fn: Callable[[np.ndarray], float] = np.mean,
) -> dict[str, float | int]:
    """Circular moving-block bootstrap confidence interval for autocorrelated series.

    Preserves short-horizon serial correlation (default 24h blocks) when estimating
    uncertainty on financial return or reward time series.

    Args:
        series: 1D finite time series.
        n_resamples: Number of bootstrap replicates.
        block_size: Length of each contiguous circular block (hours).
        alpha: Two-sided significance level (e.g., ``0.05`` for a 95% CI).
        seed: Random seed for reproducible resampling.
        stat_fn: Scalar summary function applied to each resampled series.

    Returns:
        Dictionary with ``estimate``, ``ci_low``, ``ci_high``, ``std_error``,
        ``alpha``, ``n_resamples``, and ``block_size``.
    """
    values = _to_finite_1d(series, "series")
    require(len(values) >= 1, "series must be non-empty")
    require(n_resamples >= 1, "n_resamples must be >= 1")
    require(block_size >= 1, "block_size must be >= 1")
    require(0.0 < alpha < 1.0, "alpha must lie strictly in (0, 1)")

    n = len(values)
    eff_block = min(block_size, n)
    n_blocks = math.ceil(n / eff_block)
    rng = np.random.default_rng(seed)

    starts = rng.integers(0, n, size=(n_resamples, n_blocks))
    offsets = np.arange(eff_block, dtype=np.int64)
    idx = ((starts[..., None] + offsets) % n).reshape(n_resamples, -1)[:, :n]
    samples = values[idx]

    if stat_fn is np.mean:
        replicates = samples.mean(axis=1)
    else:
        replicates = np.array(
            [float(stat_fn(row)) for row in samples], dtype=np.float64
        )

    finite_reps = replicates[np.isfinite(replicates)]
    require(len(finite_reps) >= 1, "All bootstrap replicates were non-finite")

    return {
        "estimate": float(stat_fn(values)),
        "ci_low": float(np.quantile(finite_reps, alpha / 2.0)),
        "ci_high": float(np.quantile(finite_reps, 1.0 - alpha / 2.0)),
        "std_error": float(np.std(finite_reps, ddof=1))
        if len(finite_reps) > 1
        else 0.0,
        "alpha": float(alpha),
        "n_resamples": int(n_resamples),
        "block_size": int(eff_block),
    }


def holm_bonferroni(p_values: Sequence[float] | np.ndarray) -> list[float]:
    """Adjust raw p-values using the step-down Holm-Bonferroni FWER procedure.

    Args:
        p_values: Sequence of raw p-values in ``[0, 1]``.

    Returns:
        List of adjusted p-values in the original input order, bounded in ``[0, 1]``.
    """
    raw = _to_finite_1d(p_values, "p_values")
    require(bool(((raw >= 0.0) & (raw <= 1.0)).all()), "p_values must lie in [0, 1]")
    m = len(raw)
    if m == 0:
        return []

    order = np.argsort(raw, kind="mergesort")
    multipliers = np.arange(m, 0, -1, dtype=np.float64)
    adjusted_sorted = np.minimum(1.0, np.maximum.accumulate(raw[order] * multipliers))

    adjusted = np.empty(m, dtype=np.float64)
    adjusted[order] = adjusted_sorted
    return [float(x) for x in adjusted]


def deflated_sharpe_ratio(
    sharpe: float,
    n_obs: int,
    n_trials: int,
    skew: float = 0.0,
    kurtosis: float = 3.0,
    *,
    trial_sr_std: float | None = None,
) -> float:
    """Compute the Deflated Sharpe Ratio (Bailey & Lopez de Prado, 2014).

    Estimates the probability that the true per-period Sharpe ratio exceeds the
    expected maximum Sharpe ratio attainable by chance across ``n_trials``
    independent backtest configurations, adjusting for return skewness and kurtosis.

    Args:
        sharpe: Observed per-period (non-annualized) Sharpe ratio.
        n_obs: Number of return observations in the evaluation sample (``>= 2``).
        n_trials: Number of tested strategy/hyperparameter trials (``>= 1``).
        skew: Sample return skewness (``0.0`` for Gaussian).
        kurtosis: Sample raw return kurtosis (``3.0`` for Gaussian).
        trial_sr_std: Optional cross-sectional standard deviation of Sharpe ratios
            across trials. Defaults to the null sampling std ``1 / sqrt(n_obs - 1)``.

    Returns:
        Probability in ``[0.0, 1.0]`` that the strategy skill is not a multiple-testing
        artifact.
    """
    require(np.isfinite(sharpe), "sharpe must be finite")
    require(n_obs >= 2, "n_obs must be >= 2")
    require(n_trials >= 1, "n_trials must be >= 1")
    require(np.isfinite(skew) and np.isfinite(kurtosis), "skew/kurtosis must be finite")

    sr_std = 1.0 / math.sqrt(n_obs - 1) if trial_sr_std is None else float(trial_sr_std)
    require(np.isfinite(sr_std) and sr_std > 0.0, "trial_sr_std must be positive")

    if n_trials == 1:
        sr_benchmark = 0.0
    else:
        z_1 = _STD_NORMAL.inv_cdf(1.0 - 1.0 / n_trials)
        z_2 = _STD_NORMAL.inv_cdf(1.0 - 1.0 / (n_trials * math.e))
        e_max_z = (1.0 - _EULER_MASCHERONI) * z_1 + _EULER_MASCHERONI * z_2
        sr_benchmark = sr_std * e_max_z

    variance_term = 1.0 - skew * sharpe + ((kurtosis - 1.0) / 4.0) * (sharpe**2)
    denom = math.sqrt(max(1e-12, variance_term))
    z_score = (sharpe - sr_benchmark) * math.sqrt(n_obs - 1) / denom
    return float(_STD_NORMAL.cdf(z_score))

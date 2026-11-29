"""Shared constants, validation, I/O, and aggregation utilities for RL experiments.

This module serves as the single source of truth for validation window schedules,
canonical hyperparameters, schema-tolerant run loading, atomic output writing,
artifact SHA-256 verification, and paired multi-seed experiment aggregation.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import logging
import shutil
import tempfile
from collections.abc import Iterable, Iterator, Mapping, Sequence
from contextlib import contextmanager
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import torch

logger = logging.getLogger(__name__)

ROOT: Path = Path(__file__).resolve().parents[2]
RESULTS: Path = ROOT / "results"
MODELS: Path = ROOT / "models"
FIGURES: Path = ROOT / "figures"

SEEDS: tuple[int, ...] = (42, 43, 44)
TRAIN_START: str = "2025-08-17"

HISTORICAL_POSITIONS: tuple[float, ...] = (-1, 0, 0.5, 1, 2)
DEFAULT_ACTION_LABELS: tuple[str, ...] = (
    "Short",
    "Cash",
    "Long 0.5",
    "Long 1",
    "Long 2",
)
POSITION_LABELS: dict[float, str] = {
    -1.0: "Short 1",
    -0.5: "Short 0.5",
    0.0: "Cash",
    0.25: "Long 0.25",
    0.5: "Long 0.5",
    0.75: "Long 0.75",
    1.0: "Long 1",
    2.0: "Long 2",
}

BASELINES: tuple[str, ...] = ("Random", "BuyAndHold", "Cash", "Short")
ACTION_COLUMNS_5: tuple[str, ...] = tuple(f"action_{i}_count" for i in range(5))
VALIDATION_NUMERIC_METRICS: tuple[str, ...] = (
    "portfolio_return",
    "market_return",
    "excess_return",
    "total_reward",
)

# Validation windows: (start_utc_date, end_utc_date_exclusive, expected_hourly_steps).
WINDOWS: dict[str, tuple[str, str, int]] = {
    "V1": ("2026-04-17", "2026-05-17", 719),
    "V2": ("2026-05-17", "2026-06-17", 743),
    "V3": ("2026-06-17", "2026-07-17", 719),
    "V4": ("2026-07-17", "2026-08-17", 743),
}

# Frozen baseline DDQN hyperparameters shared across E5d, E8, E9, E10, and E11.
COMMON_CONFIG: dict[str, Any] = {
    "algorithm": "ddqn",
    "feature_set": "base",
    "device": "cpu",
    "steps": 80000,
    "lr": 0.0001,
    "gamma": 0.99,
    "hidden_size": 128,
    "buffer_size": 50000,
    "batch_size": 64,
    "target_update_freq": 250,
    "learning_starts": 1000,
    "train_freq": 4,
    "epsilon_decay_steps": 40000,
    "epsilon_min": 0.1,
}

DEFAULT_EXPECTED_UPDATES: int = 19751
STATE_SIZE_BASE: int = 7


def require(
    condition: Any,
    message: str,
    exc_type: type[Exception] = ValueError,
) -> None:
    """Raise ``exc_type`` with ``message`` when ``condition`` is falsy.

    Replaces runtime ``assert`` statements so validation remains active even
    under ``python -O``.

    Args:
        condition: Boolean-convertible invariant to verify.
        message: Error description raised on failure.
        exc_type: Exception class to raise (defaults to ``ValueError``).
    """
    if not bool(condition):
        raise exc_type(message)


def require_allclose(
    actual: Any,
    expected: Any,
    *,
    atol: float = 1e-8,
    rtol: float = 1e-10,
    message: str = "Numerical reconciliation failed",
) -> None:
    """Verify two scalars or arrays agree within numerical tolerances.

    Args:
        actual: Computed value or array.
        expected: Reference value or array.
        atol: Absolute tolerance.
        rtol: Relative tolerance.
        message: Context included in the raised ``ValueError``.
    """
    if not np.allclose(actual, expected, atol=atol, rtol=rtol):
        max_diff = float(np.max(np.abs(np.asarray(actual) - np.asarray(expected))))
        raise ValueError(
            f"{message} (max abs diff={max_diff:.3e}, atol={atol}, rtol={rtol})"
        )


def require_array_equal(
    actual: Any,
    expected: Any,
    *,
    message: str = "Array equality check failed",
) -> None:
    """Verify two arrays match element-for-element.

    Args:
        actual: Computed sequence or array.
        expected: Reference sequence or array.
        message: Context included in the raised ``ValueError``.
    """
    if not np.array_equal(np.asarray(actual), np.asarray(expected)):
        raise ValueError(message)


def require_frames_close(
    left: pd.DataFrame,
    right: pd.DataFrame,
    *,
    atol: float = 1e-12,
    rtol: float = 1e-9,
    context: str = "DataFrame comparison",
) -> None:
    """Verify two DataFrames share schema and agree within tolerances.

    Numeric columns are checked with ``np.allclose(..., equal_nan=True)``;
    non-numeric columns are compared for exact value equality.

    Args:
        left: First DataFrame.
        right: Second DataFrame.
        atol: Absolute tolerance for numeric columns.
        rtol: Relative tolerance for numeric columns.
        context: Label included in raised error messages.
    """
    require(
        list(left.columns) == list(right.columns),
        f"{context}: column mismatch ({list(left.columns)} != {list(right.columns)})",
    )
    require(
        len(left) == len(right),
        f"{context}: row count mismatch ({len(left)} != {len(right)})",
    )
    left_reset = left.reset_index(drop=True)
    right_reset = right.reset_index(drop=True)
    for col in left_reset.columns:
        left_col = left_reset[col]
        right_col = right_reset[col]
        if pd.api.types.is_bool_dtype(left_col) or pd.api.types.is_bool_dtype(
            right_col
        ):
            require(
                bool((left_col.astype(bool) == right_col.astype(bool)).all()),
                f"{context}: boolean mismatch in column '{col}'",
            )
        elif pd.api.types.is_numeric_dtype(left_col) and pd.api.types.is_numeric_dtype(
            right_col
        ):
            left_arr = left_col.to_numpy(dtype=float)
            right_arr = right_col.to_numpy(dtype=float)
            require(
                bool(
                    np.allclose(
                        left_arr, right_arr, atol=atol, rtol=rtol, equal_nan=True
                    )
                ),
                f"{context}: numeric mismatch in column '{col}'",
            )
        else:
            require(
                bool((left_col.astype(str) == right_col.astype(str)).all()),
                f"{context}: string mismatch in column '{col}'",
            )


def sha256_file(path: Path) -> str:
    """Return the lowercase hexadecimal SHA-256 digest of ``path``."""
    return hashlib.sha256(path.read_bytes()).hexdigest()


def snapshot_hashes(paths: Iterable[Path]) -> dict[Path, str]:
    """Compute SHA-256 digests for all protected artifact paths before a run."""
    return {path: sha256_file(path) for path in paths}


def verify_hashes(hashes: Mapping[Path, str]) -> None:
    """Verify every snapshotted file still matches its original SHA-256 digest."""
    for path, original in hashes.items():
        if sha256_file(path) != original:
            raise RuntimeError(f"Protected file changed: {path}")


def read_json(path: Path) -> dict[str, Any]:
    """Load a UTF-8 JSON object from ``path``."""
    return json.loads(path.read_text(encoding="utf-8"))


def check_output_target(target: Path, *, overwrite: bool = False) -> None:
    """Fail fast if ``target`` exists and ``overwrite`` is disabled."""
    if target.exists() and not overwrite:
        raise FileExistsError(
            f"Output already exists (pass --overwrite or --output-dir): {target}"
        )


@contextmanager
def atomic_output_dir(
    target: Path,
    *,
    overwrite: bool = False,
) -> Iterator[Path]:
    """Stage directory outputs in a sibling temp folder and publish atomically.

    All writes occur inside a temporary sibling directory created via
    ``Path(temp) / "staging"`` so partial outputs are never left behind on
    failure. On clean exit, the staging directory is renamed into ``target``.

    Args:
        target: Final destination directory path.
        overwrite: Replace an existing ``target`` directory when ``True``.

    Yields:
        Path to the writable temporary staging directory.
    """
    check_output_target(target, overwrite=overwrite)
    target.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory(dir=target.parent) as temp:
        staging = Path(temp) / "staging"
        staging.mkdir()
        yield staging

        if target.exists():
            if not overwrite:
                raise FileExistsError(target)
            if target.is_dir():
                shutil.rmtree(target)
            else:
                target.unlink()
        staging.rename(target)


def run_name(
    window: str,
    experiment: str,
    seed: int,
    *,
    v4_suffix: str,
) -> str:
    """Resolve the canonical run directory name for a study experiment.

    Args:
        window: Validation window identifier (``"V1"`` .. ``"V4"``).
        experiment: Experiment code (e.g., ``"E5d"``, ``"E8a"``, ``"E10d"``).
        seed: Random seed.
        v4_suffix: Study suffix used for non-control V4 runs (e.g., ``"per"``,
            ``"gamma"``, ``"positions"``, ``"hyperparameters"``).

    Returns:
        Canonical run folder name under ``results/`` and ``models/``.
    """
    if window == "V4":
        if experiment == "E5d":
            return f"E5d_exploration_seed{seed}"
        return f"{experiment}_{v4_suffix}_seed{seed}"
    return f"R_{window}_{experiment}_seed{seed}"


def planned_updates(
    steps: int,
    train_freq: int,
    learning_starts: int,
    batch_size: int,
) -> int:
    """Compute exact optimizer update count for a fixed interaction budget.

    Updates occur at step ``t`` whenever ``t >= max(learning_starts, batch_size)``
    and ``t % train_freq == 0`` over ``t in [1, steps]``.
    """
    first = max(learning_starts, batch_size)
    return steps // train_freq - (first - 1) // train_freq


def expected_mlp_parameters(
    *,
    state_size: int = STATE_SIZE_BASE,
    hidden_size: int = 128,
    n_actions: int = 5,
) -> int:
    """Return the exact scalar parameter count of the 2-hidden-layer Q-network."""
    return (
        state_size * hidden_size
        + hidden_size
        + hidden_size * hidden_size
        + hidden_size
        + hidden_size * n_actions
        + n_actions
    )


def validate_run_config(
    config: Mapping[str, Any],
    *,
    run_id: str,
    expected: Mapping[str, Any],
    optional_defaults: Mapping[str, Any] | None = None,
) -> None:
    """Validate mandatory and schema-optional configuration fields.

    Args:
        config: Parsed ``config.json`` mapping.
        run_id: Run identifier used in error messages.
        expected: Required key-value pairs that must exist and match.
        optional_defaults: Keys that may be absent in older historical schemas,
            mapped to ``(default_value, expected_value)`` pairs.
    """
    for key, value in expected.items():
        require(
            key in config and config[key] == value,
            f"Config mismatch for {run_id}: key={key!r}, "
            f"got={config.get(key)!r}, expected={value!r}",
        )
    if optional_defaults:
        for key, (default_value, expected_value) in optional_defaults.items():
            actual = config.get(key, default_value)
            require(
                actual == expected_value,
                f"Optional config mismatch for {run_id}: key={key!r}, "
                f"got={actual!r}, expected={expected_value!r}",
            )


def load_and_validate_training(
    folder: Path,
    *,
    run_id: str,
    steps: int,
    expected_updates: int,
    expected_epsilon: float | None = 0.1,
    check_step_sum: bool = False,
    check_finite_losses: bool = True,
    check_finite_rewards: bool = False,
) -> pd.DataFrame:
    """Load and validate ``training.csv`` for a single training run.

    Args:
        folder: Directory containing ``training.csv``.
        run_id: Run identifier for error reporting.
        steps: Expected final ``global_step``.
        expected_updates: Expected final ``updates`` count.
        expected_epsilon: Expected terminal epsilon, or ``None`` to skip check.
        check_step_sum: Whether to assert ``episode_steps.sum() == steps``.
        check_finite_losses: Whether to validate finite ``mean_loss`` values.
        check_finite_rewards: Whether to validate finite ``total_reward`` values.

    Returns:
        Validated ``training.csv`` DataFrame.
    """
    training = pd.read_csv(folder / "training.csv")
    require(len(training) > 0, f"Empty training log: {run_id}")
    last = training.iloc[-1]
    require(
        int(last["global_step"]) == steps,
        f"Unexpected final step for {run_id}: {last['global_step']} != {steps}",
    )
    require(
        int(last["updates"]) == expected_updates,
        f"Update count mismatch for {run_id}: {last['updates']} != {expected_updates}",
    )
    if check_step_sum:
        require(
            int(training["episode_steps"].sum()) == steps,
            f"Episode step sum mismatch for {run_id}",
        )
    if expected_epsilon is not None:
        require(
            bool(np.isclose(last["epsilon"], expected_epsilon)),
            f"Unexpected terminal epsilon for {run_id}: {last['epsilon']}",
        )
    if check_finite_losses:
        losses = training["mean_loss"].dropna()
        require(
            len(losses) > 0 and bool(np.isfinite(losses).all()),
            f"Non-finite training losses for {run_id}",
        )
        require(
            bool(np.isfinite(last["mean_loss"])),
            f"Non-finite final loss for {run_id}",
        )
    if check_finite_rewards:
        require(
            bool(np.isfinite(training["total_reward"]).all()),
            f"Non-finite training rewards for {run_id}",
        )
    return training


def validate_validation_row(
    row: Mapping[str, Any],
    *,
    run_id: str,
    seed: int,
    expected_steps: int,
    n_actions: int,
    max_action_cols: int = 5,
) -> list[int]:
    """Validate one row of ``validation.csv`` and return integer action counts."""
    require(int(row["seed"]) == seed, f"Seed mismatch in validation: {run_id}")
    require(
        int(row["steps"]) == expected_steps,
        f"Step count mismatch in validation: {run_id}",
    )
    require(not bool(row["terminated"]), f"Unexpected termination: {run_id}")
    require(bool(row["truncated"]), f"Expected truncation at horizon: {run_id}")
    for key in VALIDATION_NUMERIC_METRICS:
        require(bool(np.isfinite(row[key])), f"Non-finite {key} in {run_id}")
    require(
        0 <= int(row["action_changes"]) <= expected_steps,
        f"Invalid action_changes in {run_id}: {row['action_changes']}",
    )

    raw_counts = [row[f"action_{i}_count"] for i in range(n_actions)]
    require(bool(np.isfinite(raw_counts).all()), f"Non-finite action counts: {run_id}")
    require(
        all(c >= 0 and c == int(c) for c in raw_counts),
        f"Invalid action counts in {run_id}: {raw_counts}",
    )
    counts = [int(c) for c in raw_counts]
    require(
        sum(counts) == expected_steps,
        f"Action count sum mismatch in {run_id}: {sum(counts)} != {expected_steps}",
    )
    for i in range(n_actions, max(max_action_cols, n_actions)):
        key = f"action_{i}_count"
        if key in row:
            require(
                pd.isna(row[key]), f"Unexpected extra action count {key} in {run_id}"
            )
    return counts


def verify_checkpoint_weights(
    run_id: str,
    *,
    state_size: int = STATE_SIZE_BASE,
    hidden_size: int = 128,
    n_actions: int = 5,
    models_dir: Path = MODELS,
    required: bool = False,
) -> int:
    """Verify saved Q-network weights if available and return parameter count.

    When ``models/<run_id>/dqn.pt`` is absent (for example in a fresh clone
    without gitignored checkpoints) and ``required`` is ``False``, this falls
    back cleanly to the analytical parameter count.

    Args:
        run_id: Canonical run directory name.
        state_size: Input state dimension.
        hidden_size: MLP hidden width.
        n_actions: Output action count.
        models_dir: Root directory storing trained checkpoints.
        required: If ``True``, raise ``FileNotFoundError`` when missing.

    Returns:
        Exact scalar parameter count for the Q-network.
    """
    expected_params = expected_mlp_parameters(
        state_size=state_size,
        hidden_size=hidden_size,
        n_actions=n_actions,
    )
    checkpoint = models_dir / run_id / "dqn.pt"
    if not checkpoint.is_file():
        if required:
            raise FileNotFoundError(f"Missing checkpoint weights: {checkpoint}")
        logger.debug("Skipping weight verification (checkpoint absent): %s", checkpoint)
        return expected_params

    weights = torch.load(checkpoint, map_location="cpu", weights_only=True)
    require(
        all(bool(torch.isfinite(tensor).all().item()) for tensor in weights.values()),
        f"Non-finite weights in checkpoint: {run_id}",
    )
    parameters = sum(tensor.numel() for tensor in weights.values())
    require(
        parameters == expected_params,
        f"Parameter count mismatch for {run_id}: {parameters} != {expected_params}",
    )
    return parameters


def validate_experiment_panel(
    frame: pd.DataFrame,
    *,
    expected_rows: int,
    seeds_per_cell: int = 3,
    market_col: str = "market_return",
) -> None:
    """Validate completeness and consistency of a multi-window run panel."""
    require(
        len(frame) == expected_rows,
        f"Expected {expected_rows} run rows, got {len(frame)}",
    )
    require(
        not bool(frame.duplicated(["window", "experiment", "seed"]).any()),
        "Duplicate (window, experiment, seed) rows detected",
    )
    require(
        bool(frame.groupby(["window", "experiment"]).size().eq(seeds_per_cell).all()),
        f"Expected exactly {seeds_per_cell} seeds per (window, experiment)",
    )
    require(
        bool(frame.groupby("window")[market_col].nunique().eq(1).all()),
        f"Inconsistent {market_col} within a validation window",
    )


def add_paired_control_columns(
    frame: pd.DataFrame,
    *,
    control_experiment: str = "E5d",
    return_col: str = "return_pct",
    excess_col: str = "excess_pct",
    random_col: str | None = None,
    win_eps: float = 1e-9,
) -> pd.DataFrame:
    """Attach paired control return and win indicators to a run table.

    Args:
        frame: Run-level DataFrame containing ``window``, ``experiment``, ``seed``,
            ``return_col``, and ``excess_col``.
        control_experiment: Control experiment name (default ``"E5d"``).
        return_col: Return column in percentage points.
        excess_col: Excess return column in percentage points.
        random_col: Optional matched Random baseline return column.
        win_eps: Minimum positive margin used to score wins.

    Returns:
        Copy of ``frame`` augmented with ``e5d_return_pct``, ``gain_vs_e5d``,
        ``positive``, ``market_win``, ``e5d_win``, and (when ``random_col`` is
        set) ``random_win``.
    """
    control = frame.loc[
        frame["experiment"] == control_experiment,
        ["window", "seed", return_col],
    ].rename(columns={return_col: "e5d_return_pct"})
    merged = frame.merge(
        control,
        on=["window", "seed"],
        how="left",
        validate="many_to_one",
    )
    require(
        len(merged) == len(frame) and not bool(merged["e5d_return_pct"].isna().any()),
        f"Failed to match control experiment {control_experiment!r} on (window, seed)",
    )
    merged["gain_vs_e5d"] = merged[return_col] - merged["e5d_return_pct"]
    merged["positive"] = merged[return_col] > 0
    merged["market_win"] = merged[excess_col] > win_eps
    merged["e5d_win"] = merged["gain_vs_e5d"] > win_eps
    if random_col is not None:
        merged["random_win"] = (merged[return_col] - merged[random_col]) > win_eps
    return merged


def compute_paired_gains(
    frame: pd.DataFrame,
    *,
    index_cols: Sequence[str] = ("window", "seed"),
    experiment_col: str = "experiment",
    value_col: str = "gain_vs_e5d",
    order: Sequence[str] | None = None,
) -> pd.DataFrame:
    """Pivot paired gains into a wide table indexed by ``index_cols``."""
    pivoted = frame.pivot(
        index=list(index_cols),
        columns=experiment_col,
        values=value_col,
    )
    if order is not None:
        pivoted = pivoted[list(order)]
    return pivoted


def summarize_runs(
    frame: pd.DataFrame,
    group_cols: Sequence[str],
    *,
    action_rate_col: str = "mean_action_rate",
    extra_aggs: Mapping[str, tuple[str, str]] | None = None,
    sort_by: str | None = None,
    ascending: bool = False,
) -> pd.DataFrame:
    """Aggregate run-level metrics across seeds and/or validation windows.

    Args:
        frame: Run-level panel containing standard return and win columns.
        group_cols: Grouping columns (e.g., ``["experiment"]``).
        action_rate_col: Column name for aggregated ``action_change_rate_pct``.
        extra_aggs: Additional pandas named aggregations to include.
        sort_by: Optional column name used to sort the output table.
        ascending: Sort direction when ``sort_by`` is provided.

    Returns:
        Aggregated summary DataFrame with a flat column index.
    """
    aggs: dict[str, tuple[str, str]] = {
        "runs": ("seed", "count"),
        "mean_return_pct": ("return_pct", "mean"),
        "std_return_pct": ("return_pct", "std"),
        "worst_return_pct": ("return_pct", "min"),
        "best_return_pct": ("return_pct", "max"),
        "mean_excess_pct": ("excess_pct", "mean"),
        "mean_gain_vs_e5d": ("gain_vs_e5d", "mean"),
        "mean_action_changes": ("action_changes", "mean"),
        action_rate_col: ("action_change_rate_pct", "mean"),
        "positive_runs": ("positive", "sum"),
        "market_wins": ("market_win", "sum"),
        "e5d_wins": ("e5d_win", "sum"),
    }
    if extra_aggs:
        aggs.update(extra_aggs)
    summary = frame.groupby(list(group_cols)).agg(**aggs).reset_index()
    if sort_by is not None:
        summary = summary.sort_values(sort_by, ascending=ascending).reset_index(
            drop=True
        )
    return summary


def add_output_args(
    parser: argparse.ArgumentParser,
    *,
    include_figures_dir: bool = False,
) -> None:
    """Register standard ``--output-dir`` and ``--overwrite`` CLI flags.

    Args:
        parser: Argument parser to mutate in place.
        include_figures_dir: Whether to also register ``--figures-dir`` for
            analyzers that emit both CSV tables and matplotlib figures.
    """
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=None,
        help=(
            "Destination directory for generated outputs "
            "(defaults to canonical repo path)."
        ),
    )
    if include_figures_dir:
        parser.add_argument(
            "--figures-dir",
            type=Path,
            default=None,
            help=(
                "Destination directory for generated figures "
                "(defaults to <output-dir>/figures when --output-dir is set)."
            ),
        )
    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Allow replacing an existing output directory.",
    )


def resolve_dual_outputs(
    args: argparse.Namespace,
    *,
    default_results: Path,
    default_figures: Path,
) -> tuple[Path, Path]:
    """Resolve CSV and figure output directories safely from CLI arguments.

    When ``--output-dir`` is provided without ``--figures-dir``, figures are
    placed under ``<output-dir>/figures`` so tracked repository directories
    under ``figures/`` are never modified during isolated test runs.
    """
    if args.output_dir is not None:
        results_dir = args.output_dir
        figures_dir = (
            args.figures_dir
            if getattr(args, "figures_dir", None) is not None
            else results_dir / "figures"
        )
    else:
        results_dir = default_results
        figures_dir = (
            args.figures_dir
            if getattr(args, "figures_dir", None) is not None
            else default_figures
        )
    return results_dir, figures_dir


# ---------------------------------------------------------------------------
# Study registries and validated single-run loaders (E8, E9, E10, E11)
# ---------------------------------------------------------------------------

PER_EXPERIMENTS: dict[str, float | None] = {
    "E5d": None,
    "E8u": 0.0,
    "E8a": 0.3,
    "E8b": 0.6,
    "E8c": 1.0,
}

GAMMA_EXPERIMENTS: dict[str, float] = {
    "E9a": 0.90,
    "E9b": 0.95,
    "E9c": 0.98,
    "E5d": 0.99,
    "E9d": 0.995,
}

ACTION_SPACE_EXPERIMENTS: dict[str, list[float]] = {
    "E5d": list(HISTORICAL_POSITIONS),
    "E10a": [-1, 0, 1],
    "E10b": [0, 0.5, 1],
    "E10c": [-1, -0.5, 0, 0.5, 1],
    "E10d": [-1, -0.5, 0, 0.25, 0.5, 0.75, 1],
}

ACTION_SPACE_ALL_POSITIONS: list[float] = sorted(
    {pos for values in ACTION_SPACE_EXPERIMENTS.values() for pos in values}
)

HYPERPARAM_EXPERIMENTS: dict[str, dict[str, int]] = {
    "E5d": {},
    "E11a": {"buffer_size": 10000},
    "E11b": {"buffer_size": 25000},
    "E11c": {"buffer_size": 100000},
    "E11d": {"batch_size": 32},
    "E11e": {"batch_size": 128},
    "E11f": {"batch_size": 256},
    "E11g": {"target_update_freq": 100},
    "E11h": {"target_update_freq": 500},
    "E11i": {"target_update_freq": 1000},
    "E11j": {"train_freq": 1},
    "E11k": {"train_freq": 8},
}

HYPERPARAM_KEYS: tuple[str, ...] = (
    "buffer_size",
    "batch_size",
    "target_update_freq",
    "train_freq",
)
HYPERPARAM_BUDGET_KEYS: tuple[str, ...] = (
    "updates",
    "sampled_transitions",
    "target_syncs",
    "buffer_occupancy",
)


def _window_expected_config(
    window: str,
    seed: int,
    overrides: Mapping[str, Any] | None = None,
) -> tuple[dict[str, Any], int]:
    """Build expected config mapping and step count for a validation window."""
    start, end, steps = WINDOWS[window]
    expected: dict[str, Any] = {
        **COMMON_CONFIG,
        "seed": seed,
        "train_start": TRAIN_START,
        "train_end_exclusive": start,
        "validation_start": start,
        "validation_end_exclusive": end,
    }
    if overrides:
        expected.update(overrides)
    return expected, steps


def load_per_run(
    window: str,
    experiment: str,
    seed: int,
    *,
    include_training_stats: bool = False,
) -> dict[str, Any]:
    """Validate and load one E8 Prioritized Experience Replay run."""
    run_id = run_name(window, experiment, seed, v4_suffix="per")
    folder = RESULTS / run_id
    alpha = PER_EXPERIMENTS[experiment]

    config = read_json(folder / "config.json")
    expected, steps = _window_expected_config(window, seed)
    if experiment != "E5d" or window != "V4":
        expected["window"] = window
        expected["turnover_penalty"] = 0
    if alpha is not None:
        expected.update(
            {
                "replay": "per",
                "per_alpha": alpha,
                "per_beta_start": 0.4,
                "per_beta_end": 1.0,
                "per_updates": DEFAULT_EXPECTED_UPDATES,
            }
        )
    validate_run_config(config, run_id=run_id, expected=expected)

    training = load_and_validate_training(
        folder,
        run_id=run_id,
        steps=COMMON_CONFIG["steps"],
        expected_updates=DEFAULT_EXPECTED_UPDATES,
        expected_epsilon=None,
        check_finite_losses=False,
    )
    validation = pd.read_csv(folder / "validation.csv")
    agent_rows = validation.loc[validation["agent"] == "DDQN"]
    require(len(agent_rows) == 1, f"Expected 1 DDQN row in {run_id}")
    row = agent_rows.iloc[0].to_dict()
    validate_validation_row(
        row, run_id=run_id, seed=seed, expected_steps=steps, n_actions=5
    )

    result: dict[str, Any] = {
        "window": window,
        "experiment": experiment,
        "alpha": alpha,
        "run": run_id,
        **row,
        "return_pct": 100.0 * row["portfolio_return"],
        "excess_pct": 100.0 * row["excess_return"],
        "action_change_rate_pct": 100.0 * row["action_changes"] / steps,
    }
    if include_training_stats:
        result["training_reward"] = float(training["total_reward"].sum())
        result["final_episode_loss"] = float(training.iloc[-1]["mean_loss"])
    return result


def load_gamma_run(window: str, experiment: str, seed: int) -> dict[str, Any]:
    """Validate and load one E9 discount-factor sweep run."""
    run_id = run_name(window, experiment, seed, v4_suffix="gamma")
    folder = RESULTS / run_id
    gamma = GAMMA_EXPERIMENTS[experiment]

    config = read_json(folder / "config.json")
    expected, steps = _window_expected_config(window, seed, overrides={"gamma": gamma})
    validate_run_config(
        config,
        run_id=run_id,
        expected=expected,
        optional_defaults={
            "replay": ("uniform", "uniform"),
            "turnover_penalty": (0, 0),
            "window": ("V4", window),
        },
    )

    training = load_and_validate_training(
        folder,
        run_id=run_id,
        steps=COMMON_CONFIG["steps"],
        expected_updates=DEFAULT_EXPECTED_UPDATES,
        expected_epsilon=0.1,
    )
    validation = pd.read_csv(folder / "validation.csv")
    agent_rows = validation.loc[validation["agent"] == "DDQN"]
    require(len(agent_rows) == 1, f"Expected 1 DDQN row in {run_id}")
    row = agent_rows.iloc[0].to_dict()
    validate_validation_row(
        row, run_id=run_id, seed=seed, expected_steps=steps, n_actions=5
    )

    return {
        "window": window,
        "experiment": experiment,
        "gamma": gamma,
        "run": run_id,
        **row,
        "return_pct": 100.0 * row["portfolio_return"],
        "excess_pct": 100.0 * row["excess_return"],
        "action_change_rate_pct": 100.0 * row["action_changes"] / steps,
        "training_reward": float(training["total_reward"].sum()),
        "final_loss": float(training.iloc[-1]["mean_loss"]),
    }


def _validate_action_space_baselines(
    validation: pd.DataFrame,
    ref: pd.DataFrame,
    *,
    run_id: str,
    experiment: str,
    seed: int,
    steps: int,
    positions: Sequence[float],
) -> None:
    """Validate every agent and baseline row for an E10 action-space run."""
    historical = list(HISTORICAL_POSITIONS)
    require(len(validation) == 5, f"Expected 5 validation rows: {run_id}")
    require(
        set(validation["agent"]) == {"DDQN", *BASELINES},
        f"Unexpected agent set in {run_id}",
    )
    max_cols = max(5, len(positions))
    for _, row in validation.iterrows():
        name = str(row["agent"])
        matched = name in {"DDQN", "Random"}
        active = list(positions) if matched else historical
        if experiment != "E5d":
            require(
                json.loads(row["action_positions"]) == active,
                f"action_positions mismatch in {run_id}/{name}",
            )
            require(
                row["action_scope"] == ("matched" if matched else "historical"),
                f"action_scope mismatch in {run_id}/{name}",
            )
        validate_validation_row(
            row,
            run_id=f"{run_id}/{name}",
            seed=seed,
            expected_steps=steps,
            n_actions=len(active),
            max_action_cols=max_cols,
        )
        require(
            bool(np.isclose(row["market_return"], ref.loc["DDQN", "market_return"])),
            f"Market return mismatch in {run_id}/{name}",
        )
        if not matched:
            for key in (*VALIDATION_NUMERIC_METRICS, "action_changes", "steps"):
                require_allclose(
                    row[key],
                    ref.loc[name, key],
                    atol=1e-10,
                    rtol=0.0,
                    message=f"Baseline {name} mismatch on {key} in {run_id}",
                )
            for i in range(5):
                col = f"action_{i}_count"
                require(
                    int(row[col]) == int(ref.loc[name, col]),
                    f"Baseline {name} action count {col} mismatch in {run_id}",
                )


def load_action_space_run(
    window: str,
    experiment: str,
    seed: int,
    *,
    verify_weights: bool = False,
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """Validate and load one E10 action-space run and its position distribution."""
    positions = ACTION_SPACE_EXPERIMENTS[experiment]
    run_id = run_name(window, experiment, seed, v4_suffix="positions")
    folder = RESULTS / run_id
    config = read_json(folder / "config.json")

    expected, steps = _window_expected_config(window, seed)
    validate_run_config(
        config,
        run_id=run_id,
        expected=expected,
        optional_defaults={
            "window": ("V4", window),
            "positions": (list(HISTORICAL_POSITIONS), positions),
            "replay": ("uniform", "uniform"),
            "turnover_penalty": (0, 0),
        },
    )

    training = load_and_validate_training(
        folder,
        run_id=run_id,
        steps=COMMON_CONFIG["steps"],
        expected_updates=DEFAULT_EXPECTED_UPDATES,
        expected_epsilon=0.1,
    )
    validation = pd.read_csv(folder / "validation.csv")
    ref_run = run_name(window, "E5d", seed, v4_suffix="positions")
    ref = pd.read_csv(RESULTS / ref_run / "validation.csv").set_index("agent")

    _validate_action_space_baselines(
        validation,
        ref,
        run_id=run_id,
        experiment=experiment,
        seed=seed,
        steps=steps,
        positions=positions,
    )
    parameters = verify_checkpoint_weights(
        run_id,
        hidden_size=config["hidden_size"],
        n_actions=len(positions),
        required=verify_weights,
    )

    agent = validation.loc[validation["agent"] == "DDQN"].iloc[0]
    random_row = validation.loc[validation["agent"] == "Random"].iloc[0]
    counts = [int(agent[f"action_{i}_count"]) for i in range(len(positions))]

    result: dict[str, Any] = {
        "window": window,
        "experiment": experiment,
        "seed": seed,
        "run": run_id,
        "positions": json.dumps(positions),
        "n_actions": len(positions),
        "parameters": parameters,
        "steps": steps,
        "return_pct": 100.0 * float(agent["portfolio_return"]),
        "market_pct": 100.0 * float(agent["market_return"]),
        "excess_pct": 100.0 * float(agent["excess_return"]),
        "random_pct": 100.0 * float(random_row["portfolio_return"]),
        "action_changes": int(agent["action_changes"]),
        "action_change_rate_pct": 100.0 * float(agent["action_changes"]) / steps,
        "mean_target_position": float(np.dot(positions, counts) / steps),
        "mean_abs_target_position": float(np.dot(np.abs(positions), counts) / steps),
        "training_reward": float(training["total_reward"].sum()),
        "final_loss": float(training.iloc[-1]["mean_loss"]),
    }
    distribution = [
        {
            "window": window,
            "experiment": experiment,
            "seed": seed,
            "position": pos,
            "available": pos in positions,
            "count": counts[positions.index(pos)] if pos in positions else np.nan,
            "steps": steps,
        }
        for pos in ACTION_SPACE_ALL_POSITIONS
    ]
    return result, distribution


def load_hyperparam_run(
    window: str,
    experiment: str,
    seed: int,
    *,
    verify_weights: bool = False,
) -> dict[str, Any]:
    """Validate and load one E11 training-hyperparameter run."""
    run_id = run_name(window, experiment, seed, v4_suffix="hyperparameters")
    folder = RESULTS / run_id
    config = read_json(folder / "config.json")

    expected, steps = _window_expected_config(
        window, seed, overrides=HYPERPARAM_EXPERIMENTS[experiment]
    )
    validate_run_config(
        config,
        run_id=run_id,
        expected=expected,
        optional_defaults={
            "replay": ("uniform", "uniform"),
            "turnover_penalty": (0, 0),
            "window": ("V4", window),
            "positions": (list(HISTORICAL_POSITIONS), list(HISTORICAL_POSITIONS)),
        },
    )

    updates = planned_updates(
        config["steps"],
        config["train_freq"],
        config["learning_starts"],
        config["batch_size"],
    )
    training = load_and_validate_training(
        folder,
        run_id=run_id,
        steps=config["steps"],
        expected_updates=updates,
        expected_epsilon=0.1,
        check_step_sum=True,
        check_finite_rewards=True,
    )

    validation = pd.read_csv(folder / "validation.csv").set_index("agent")
    ref_run = run_name(window, "E5d", seed, v4_suffix="hyperparameters")
    reference = pd.read_csv(RESULTS / ref_run / "validation.csv").set_index("agent")

    require(
        len(validation) == 5 and set(validation.index) == {"DDQN", *BASELINES},
        f"Unexpected validation rows in {run_id}",
    )
    for agent_name, row in validation.iterrows():
        validate_validation_row(
            row,
            run_id=f"{run_id}/{agent_name}",
            seed=seed,
            expected_steps=steps,
            n_actions=5,
        )
    require(
        bool(
            validation["market_return"].eq(reference.loc["DDQN", "market_return"]).all()
        ),
        f"Market return mismatch in {run_id}",
    )

    compare_cols = [*VALIDATION_NUMERIC_METRICS, "action_changes", *ACTION_COLUMNS_5]
    for baseline in BASELINES:
        require_allclose(
            validation.loc[baseline, compare_cols].astype(float),
            reference.loc[baseline, compare_cols].astype(float),
            atol=1e-10,
            rtol=0.0,
            message=f"Baseline {baseline} mismatch in {run_id}",
        )

    verify_checkpoint_weights(
        run_id,
        hidden_size=config["hidden_size"],
        n_actions=5,
        required=verify_weights,
    )

    row = validation.loc["DDQN"].to_dict()
    positions_arr = np.asarray(HISTORICAL_POSITIONS, dtype=float)
    action_counts = np.array([row[col] for col in ACTION_COLUMNS_5], dtype=int)
    return {
        "window": window,
        "experiment": experiment,
        "run": run_id,
        **row,
        **{key: config[key] for key in HYPERPARAM_KEYS},
        "gamma": config["gamma"],
        "updates": updates,
        "sampled_transitions": updates * config["batch_size"],
        "target_syncs": updates // config["target_update_freq"],
        "buffer_occupancy": min(config["steps"], config["buffer_size"]),
        "return_pct": 100.0 * float(row["portfolio_return"]),
        "market_pct": 100.0 * float(row["market_return"]),
        "excess_pct": 100.0 * float(row["excess_return"]),
        "action_change_rate_pct": 100.0 * float(row["action_changes"]) / steps,
        "mean_target_position": float(np.dot(positions_arr, action_counts) / steps),
        "mean_abs_target_position": float(
            np.dot(np.abs(positions_arr), action_counts) / steps
        ),
        "training_reward": float(training["total_reward"].sum()),
        "final_loss": float(training.iloc[-1]["mean_loss"]),
        "random_pct": 100.0 * float(validation.loc["Random", "portfolio_return"]),
    }

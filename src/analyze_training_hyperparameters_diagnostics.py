"""E11 training-hyperparameter study transaction-level financial diagnostics."""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path
from typing import Any

import pandas as pd

from src.agents.dqn import DoubleDQNAgent
from src.rl_trading.diagnostics import (
    DiagnosticsStudySpec,
    diagnose_run,
    load_eval_agent,
    run_diagnostics_cli,
)
from src.rl_trading.experiments import (
    HISTORICAL_POSITIONS,
    HYPERPARAM_EXPERIMENTS,
    RESULTS,
    SEEDS,
    WINDOWS,
    load_hyperparam_run,
    run_name,
    sha256_file,
)

OUTPUT: Path = RESULTS / "training_hyperparameters_diagnostics"

SPEC = DiagnosticsStudySpec(
    study_label="E11",
    default_output_dir=OUTPUT,
    windows=tuple(WINDOWS),
    experiments=tuple(HYPERPARAM_EXPERIMENTS),
    seeds=SEEDS,
    run_name_fn=lambda window, experiment, seed: run_name(
        window, experiment, seed, v4_suffix="hyperparameters"
    ),
    validate_run_fn=lambda window, experiment, seed: load_hyperparam_run(
        window, experiment, seed, verify_weights=True
    ),
    positions_for_experiment=lambda _experiment: HISTORICAL_POSITIONS,
    expected_transitions=105264,
    include_position_metadata=True,
    include_abs_target_metric=True,
    extra_summary_keys=(
        "buffer_size",
        "batch_size",
        "target_update_freq",
        "train_freq",
        "updates",
        "sampled_transitions",
        "target_syncs",
    ),
)

digest = sha256_file


def load_agent(
    run: str,
    seed: int,
    positions: Sequence[float] = HISTORICAL_POSITIONS,
) -> DoubleDQNAgent:
    """Load an E11 DDQN checkpoint in deterministic CPU evaluation mode."""
    return load_eval_agent(run, seed, positions)


def diagnose(
    window: str,
    experiment: str,
    seed: int,
    *,
    recompute: bool = False,
) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Replay and financially audit one E11 validation model."""
    return diagnose_run(SPEC, window, experiment, seed, recompute=recompute)


def main(argv: Sequence[str] | None = None) -> Path:
    """Run the E11 financial diagnostics CLI."""
    return run_diagnostics_cli(SPEC, __doc__ or "E11 financial diagnostics.", argv)


if __name__ == "__main__":
    main()

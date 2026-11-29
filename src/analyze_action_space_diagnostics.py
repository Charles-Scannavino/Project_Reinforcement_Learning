"""E10 action-space study transaction-level financial diagnostics."""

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
    ACTION_SPACE_EXPERIMENTS,
    RESULTS,
    SEEDS,
    WINDOWS,
    load_action_space_run,
    run_name,
    sha256_file,
)

OUTPUT: Path = RESULTS / "action_space_diagnostics"

SPEC = DiagnosticsStudySpec(
    study_label="E10",
    default_output_dir=OUTPUT,
    windows=tuple(WINDOWS),
    experiments=tuple(ACTION_SPACE_EXPERIMENTS),
    seeds=SEEDS,
    run_name_fn=lambda window, experiment, seed: run_name(
        window, experiment, seed, v4_suffix="positions"
    ),
    validate_run_fn=lambda window, experiment, seed: load_action_space_run(
        window, experiment, seed, verify_weights=True
    )[0],
    positions_for_experiment=lambda experiment: ACTION_SPACE_EXPERIMENTS[experiment],
    expected_transitions=43860,
    include_position_metadata=True,
    include_abs_target_metric=True,
)

digest = sha256_file


def load_agent(
    run: str,
    seed: int,
    positions: Sequence[float],
) -> DoubleDQNAgent:
    """Load an E10 DDQN checkpoint in deterministic CPU evaluation mode."""
    return load_eval_agent(run, seed, positions)


def diagnose(
    window: str,
    experiment: str,
    seed: int,
    *,
    recompute: bool = False,
) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Replay and financially audit one E10 validation model."""
    return diagnose_run(SPEC, window, experiment, seed, recompute=recompute)


def main(argv: Sequence[str] | None = None) -> Path:
    """Run the E10 financial diagnostics CLI."""
    return run_diagnostics_cli(SPEC, __doc__ or "E10 financial diagnostics.", argv)


if __name__ == "__main__":
    main()

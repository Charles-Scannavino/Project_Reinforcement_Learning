"""E9 discount-factor sweep transaction-level financial diagnostics."""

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
    GAMMA_EXPERIMENTS,
    HISTORICAL_POSITIONS,
    RESULTS,
    SEEDS,
    WINDOWS,
    load_gamma_run,
    run_name,
    sha256_file,
)

OUTPUT: Path = RESULTS / "gamma_diagnostics"

SPEC = DiagnosticsStudySpec(
    study_label="E9",
    default_output_dir=OUTPUT,
    windows=tuple(WINDOWS),
    experiments=tuple(GAMMA_EXPERIMENTS),
    seeds=SEEDS,
    run_name_fn=lambda window, experiment, seed: run_name(
        window, experiment, seed, v4_suffix="gamma"
    ),
    validate_run_fn=load_gamma_run,
    positions_for_experiment=lambda _experiment: HISTORICAL_POSITIONS,
    expected_transitions=43860,
)

digest = sha256_file


def load_agent(run: str, seed: int) -> DoubleDQNAgent:
    """Load an E9 DDQN checkpoint in deterministic CPU evaluation mode."""
    return load_eval_agent(run, seed, HISTORICAL_POSITIONS)


def diagnose(
    window: str,
    experiment: str,
    seed: int,
    *,
    recompute: bool = False,
) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Replay and financially audit one E9 validation model."""
    return diagnose_run(SPEC, window, experiment, seed, recompute=recompute)


def main(argv: Sequence[str] | None = None) -> Path:
    """Run the E9 financial diagnostics CLI."""
    return run_diagnostics_cli(SPEC, __doc__ or "E9 financial diagnostics.", argv)


if __name__ == "__main__":
    main()

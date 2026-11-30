"""E8 Prioritized Experience Replay transaction-level financial diagnostics."""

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
    PER_EXPERIMENTS,
    RESULTS,
    SEEDS,
    WINDOWS,
    load_per_run,
    run_name,
    sha256_file,
)

OUTPUT: Path = RESULTS / "per_diagnostics"

SPEC = DiagnosticsStudySpec(
    study_label="E8",
    default_output_dir=OUTPUT,
    windows=tuple(WINDOWS),
    experiments=tuple(PER_EXPERIMENTS),
    seeds=SEEDS,
    run_name_fn=lambda window, experiment, seed: run_name(
        window, experiment, seed, v4_suffix="per"
    ),
    validate_run_fn=load_per_run,
    positions_for_experiment=lambda _experiment: HISTORICAL_POSITIONS,
    expected_transitions=43860,
)

digest = sha256_file


def load_agent(run: str, seed: int) -> DoubleDQNAgent:
    """Load an E8 DDQN checkpoint in deterministic CPU evaluation mode."""
    return load_eval_agent(run, seed, HISTORICAL_POSITIONS)


def diagnose(
    window: str,
    experiment: str,
    seed: int,
    *,
    recompute: bool = False,
) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Replay and financially audit one E8 validation model."""
    return diagnose_run(SPEC, window, experiment, seed, recompute=recompute)


def main(argv: Sequence[str] | None = None) -> Path:
    """Run the E8 financial diagnostics CLI."""
    return run_diagnostics_cli(SPEC, __doc__ or "E8 financial diagnostics.", argv)


if __name__ == "__main__":
    main()

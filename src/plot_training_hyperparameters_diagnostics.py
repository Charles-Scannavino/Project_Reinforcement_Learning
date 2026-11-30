"""Generate the 10 financial diagnostic figures for the E11 hyperparameter study."""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path

from src.rl_trading.experiments import FIGURES, RESULTS, ROOT
from src.rl_trading.plotting import DiagnosticPlotSpec, run_diagnostic_plot_cli

SOURCE: Path = RESULTS / "training_hyperparameters_diagnostics"
OUTPUT: Path = FIGURES / "training_hyperparameters_diagnostics"
ORDER: list[str] = ["E5d", *(f"E11{suffix}" for suffix in "abcdefghijk")]

SPEC = DiagnosticPlotSpec(
    study_label="E11",
    source_dir=SOURCE,
    default_output_dir=OUTPUT,
    order=tuple(ORDER),
    expected_runs=144,
    expected_windows=48,
    expected_transitions=105264,
    action_mode="target_position",
    target_positions=(-1, 0, 0.5, 1, 2),
    action_labels=("Short 100%", "Cash", "Long 50%", "Long 100%", "Long 200%"),
    action_title="Target position distribution",
    exposure_columns=(
        "mean_target_position",
        "mean_abs_target_position",
        "mean_absolute_real_position",
    ),
    exposure_labels=(
        "Signed target",
        "Absolute target",
        "Absolute real position",
    ),
    colormap="tab20",
    wide=True,
)

__all__ = ["ORDER", "OUTPUT", "ROOT", "SOURCE", "SPEC", "main"]


def main(argv: Sequence[str] | None = None) -> Path:
    """Render E11 financial diagnostic PNGs from published or custom CSVs."""
    return run_diagnostic_plot_cli(SPEC, __doc__ or "Plot E11 diagnostics.", argv)


if __name__ == "__main__":
    main()

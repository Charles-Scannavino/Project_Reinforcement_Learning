"""Generate the 10 financial diagnostic figures for the E10 action-space study."""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path

from src.rl_trading.experiments import FIGURES, RESULTS, ROOT
from src.rl_trading.plotting import DiagnosticPlotSpec, run_diagnostic_plot_cli

SOURCE: Path = RESULTS / "action_space_diagnostics"
OUTPUT: Path = FIGURES / "action_space_diagnostics"
ORDER: list[str] = ["E5d", "E10a", "E10b", "E10c", "E10d"]

SPEC = DiagnosticPlotSpec(
    study_label="E10",
    source_dir=SOURCE,
    default_output_dir=OUTPUT,
    order=tuple(ORDER),
    expected_runs=60,
    expected_windows=20,
    expected_transitions=43860,
    action_mode="target_position",
    target_positions=(-1, -0.5, 0, 0.25, 0.5, 0.75, 1, 2),
    action_labels=(
        "Short 1",
        "Short 0.5",
        "Cash",
        "Long 0.25",
        "Long 0.5",
        "Long 0.75",
        "Long 1",
        "Long 2",
    ),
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
)

__all__ = ["ORDER", "OUTPUT", "ROOT", "SOURCE", "SPEC", "main"]


def main(argv: Sequence[str] | None = None) -> Path:
    """Render E10 financial diagnostic PNGs from published or custom CSVs."""
    return run_diagnostic_plot_cli(SPEC, __doc__ or "Plot E10 diagnostics.", argv)


if __name__ == "__main__":
    main()

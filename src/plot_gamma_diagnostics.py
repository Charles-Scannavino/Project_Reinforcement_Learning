"""Generate the 10 financial diagnostic figures for the E9 discount-factor study."""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path

from src.rl_trading.experiments import FIGURES, RESULTS, ROOT
from src.rl_trading.plotting import DiagnosticPlotSpec, run_diagnostic_plot_cli

SOURCE: Path = RESULTS / "gamma_diagnostics"
OUTPUT: Path = FIGURES / "gamma_diagnostics"
ORDER: list[str] = ["E5d", "E9a", "E9b", "E9c", "E9d"]

SPEC = DiagnosticPlotSpec(
    study_label="E9",
    source_dir=SOURCE,
    default_output_dir=OUTPUT,
    order=tuple(ORDER),
    expected_runs=60,
    expected_windows=20,
    expected_transitions=43860,
)

__all__ = ["ORDER", "OUTPUT", "ROOT", "SOURCE", "SPEC", "main"]


def main(argv: Sequence[str] | None = None) -> Path:
    """Render E9 financial diagnostic PNGs from published or custom CSVs."""
    return run_diagnostic_plot_cli(SPEC, __doc__ or "Plot E9 diagnostics.", argv)


if __name__ == "__main__":
    main()

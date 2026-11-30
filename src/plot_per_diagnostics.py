"""Generate the 10 financial diagnostic figures for the E8 PER study."""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path

from src.rl_trading.experiments import FIGURES, RESULTS, ROOT
from src.rl_trading.plotting import DiagnosticPlotSpec, run_diagnostic_plot_cli

SOURCE: Path = RESULTS / "per_diagnostics"
OUTPUT: Path = FIGURES / "per_diagnostics"
ORDER: list[str] = ["E5d", "E8u", "E8a", "E8b", "E8c"]

SPEC = DiagnosticPlotSpec(
    study_label="E8",
    source_dir=SOURCE,
    default_output_dir=OUTPUT,
    order=tuple(ORDER),
    expected_runs=60,
    expected_windows=20,
    expected_transitions=43860,
)

__all__ = ["ORDER", "OUTPUT", "ROOT", "SOURCE", "SPEC", "main"]


def main(argv: Sequence[str] | None = None) -> Path:
    """Render E8 financial diagnostic PNGs from published or custom CSVs."""
    return run_diagnostic_plot_cli(SPEC, __doc__ or "Plot E8 diagnostics.", argv)


if __name__ == "__main__":
    main()

"""Headless Matplotlib plotting primitives for RL financial diagnostics and studies.

Centralizes non-interactive ``Agg`` backend configuration, atomic figure export,
the 10-chart financial diagnostics suite shared by E8-E11, and reusable bar,
box, and grouped comparison charts for multi-window experiment analyzers.
"""

from __future__ import annotations

import argparse
import logging
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.axes import Axes
from matplotlib.figure import Figure

from src.rl_trading.experiments import (
    DEFAULT_ACTION_LABELS,
    add_output_args,
    atomic_output_dir,
    require,
)

logger = logging.getLogger(__name__)

DEFAULT_WINDOWS: tuple[str, ...] = ("V1", "V2", "V3", "V4")
INITIAL_PORTFOLIO_VALUE: float = 1000.0


@dataclass(frozen=True)
class DiagnosticPlotSpec:
    """Declarative configuration for a 10-figure financial diagnostics report.

    Attributes:
        study_label: Short study identifier printed in completion logs (e.g. ``"E8"``).
        source_dir: Directory containing the four diagnostics CSV tables.
        default_output_dir: Default directory for rendered PNG figures.
        order: Canonical display order of experiment names.
        expected_runs: Expected row count of ``run_summary.csv``.
        expected_windows: Expected row count of ``summary_by_window.csv``.
        expected_transitions: Expected row count of ``transaction_history.csv``.
        action_mode: ``"counts"`` to read ``action_{i}_count`` columns from
            ``run_summary.csv``, or ``"target_position"`` to cross-tabulate
            ``transaction_history.csv``.
        target_positions: Ordered target position grid when ``action_mode`` is
            ``"target_position"``.
        action_labels: Human-readable column labels for stacked action bars.
        action_title: Plot title for ``action_distribution.png``.
        exposure_columns: Metric columns plotted in ``exposure.png``.
        exposure_labels: Legend labels matching ``exposure_columns``.
        colormap: Optional Matplotlib colormap name for wide experiment palettes.
        wide: Use wider figure dimensions and multi-column legends for large studies.
    """

    study_label: str
    source_dir: Path
    default_output_dir: Path
    order: tuple[str, ...]
    expected_runs: int
    expected_windows: int
    expected_transitions: int
    action_mode: str = "counts"
    target_positions: tuple[float, ...] = (-1, 0, 0.5, 1, 2)
    action_labels: tuple[str, ...] = DEFAULT_ACTION_LABELS
    action_title: str = "Action distribution"
    exposure_columns: tuple[str, ...] = (
        "mean_target_position",
        "mean_absolute_real_position",
    )
    exposure_labels: tuple[str, ...] = ("Target position", "Absolute real position")
    colormap: str | None = None
    wide: bool = False


def save_figure(
    fig: Figure,
    path: Path,
    *,
    dpi: int = 200,
    zero_line: bool = False,
    bbox_inches: str | None = None,
) -> None:
    """Apply layout polish, optionally draw a zero reference line, save, and close.

    Args:
        fig: Matplotlib ``Figure`` instance to export.
        path: Destination PNG file path.
        dpi: Output resolution in dots per inch.
        zero_line: When ``True``, draws a horizontal zero line on each axes.
        bbox_inches: Optional ``bbox_inches`` argument forwarded to ``savefig``.
    """
    if zero_line:
        for ax in fig.axes:
            ax.axhline(0, color="black", linewidth=0.8)
    fig.tight_layout()
    save_kwargs: dict[str, object] = {"dpi": dpi}
    if bbox_inches is not None:
        save_kwargs["bbox_inches"] = bbox_inches
    fig.savefig(path, **save_kwargs)
    plt.close(fig)


def save_axes(
    ax: Axes,
    path: Path,
    *,
    title: str,
    ylabel: str,
    dpi: int = 200,
    zero_line: bool = True,
    grid_y: bool = False,
    bbox_inches: str | None = None,
) -> None:
    """Label an axes, apply optional styling, and export its parent figure."""
    ax.set_title(title)
    ax.set_ylabel(ylabel)
    if grid_y:
        ax.grid(axis="y", alpha=0.2)
    save_figure(
        ax.figure,
        path,
        dpi=dpi,
        zero_line=zero_line,
        bbox_inches=bbox_inches,
    )


def _series_color(colormap: str | None, index: int) -> object | None:
    if colormap is None:
        return None
    return plt.get_cmap(colormap)(index)


def plot_commissions(
    overall: pd.DataFrame,
    output_dir: Path,
    *,
    figsize: tuple[float, float] = (10, 6),
) -> Path:
    """Plot mean trading commissions in USDT per experiment."""
    dest = output_dir / "commissions.png"
    ax = overall["commissions"].plot.bar(figsize=figsize)
    save_axes(ax, dest, title="Mean trading commissions", ylabel="USDT")
    return dest


def plot_turnover_by_window(
    windows: pd.DataFrame,
    order: Sequence[str],
    output_dir: Path,
    *,
    figsize: tuple[float, float] = (12, 6),
    colormap: str | None = None,
) -> Path:
    """Plot cumulative portfolio turnover across validation windows."""
    dest = output_dir / "turnover_by_window.png"
    turnover = windows.pivot(
        index="window",
        columns="experiment",
        values="cumulative_turnover",
    ).reindex(columns=list(order))
    plot_kwargs: dict[str, object] = {"figsize": figsize}
    if colormap is not None:
        plot_kwargs["colormap"] = colormap
    ax = turnover.plot.bar(**plot_kwargs)
    save_axes(ax, dest, title="Cumulative turnover by window", ylabel="Turnover")
    return dest


def plot_max_drawdown(
    overall: pd.DataFrame,
    output_dir: Path,
    *,
    figsize: tuple[float, float] = (10, 6),
) -> Path:
    """Plot mean maximum drawdown in percent per experiment."""
    dest = output_dir / "max_drawdown.png"
    ax = (100 * overall["max_drawdown"]).plot.bar(figsize=figsize)
    save_axes(ax, dest, title="Mean maximum drawdown", ylabel="Drawdown (%)")
    return dest


def plot_hourly_volatility(
    overall: pd.DataFrame,
    output_dir: Path,
    *,
    figsize: tuple[float, float] = (10, 6),
) -> Path:
    """Plot mean hourly simple-return volatility in percent per experiment."""
    dest = output_dir / "hourly_volatility.png"
    ax = (100 * overall["hourly_volatility"]).plot.bar(figsize=figsize)
    save_axes(ax, dest, title="Mean hourly volatility", ylabel="Volatility (%)")
    return dest


def plot_risk_adjusted_returns(
    overall: pd.DataFrame,
    output_dir: Path,
    *,
    figsize: tuple[float, float] = (11, 6),
) -> Path:
    """Plot mean hourly Sharpe and Sortino ratios (zero risk-free rate)."""
    dest = output_dir / "risk_adjusted_returns.png"
    ratios = overall[["hourly_sharpe_rf0", "hourly_sortino_rf0"]].rename(
        columns={
            "hourly_sharpe_rf0": "Sharpe",
            "hourly_sortino_rf0": "Sortino",
        }
    )
    ax = ratios.plot.bar(figsize=figsize)
    save_axes(ax, dest, title="Hourly risk-adjusted returns", ylabel="Ratio")
    return dest


def plot_pnl_decomposition(
    overall: pd.DataFrame,
    output_dir: Path,
    *,
    figsize: tuple[float, float] = (12, 6),
) -> Path:
    """Plot additive P&L attribution: holding P&L, commissions, interest, net."""
    dest = output_dir / "pnl_decomposition.png"
    pnl = pd.DataFrame(
        {
            "Holding P&L": overall["holding_pnl"],
            "Commissions": -overall["commissions"],
            "Net interest": overall["net_interest_effect"],
            "Net P&L": INITIAL_PORTFOLIO_VALUE * overall["total_return"],
        }
    )
    ax = pnl.plot.bar(figsize=figsize)
    save_axes(ax, dest, title="Portfolio P&L decomposition", ylabel="USDT")
    return dest


def plot_returns_vs_commissions(
    summary: pd.DataFrame,
    order: Sequence[str],
    output_dir: Path,
    *,
    figsize: tuple[float, float] = (10, 6),
    colormap: str | None = None,
) -> Path:
    """Scatter-plot per-run portfolio returns against paid commissions."""
    dest = output_dir / "returns_vs_commissions.png"
    _, ax = plt.subplots(figsize=figsize)
    for idx, experiment in enumerate(order):
        group = summary.loc[summary["experiment"] == experiment]
        kwargs: dict[str, object] = {"label": experiment, "alpha": 0.8}
        color = _series_color(colormap, idx)
        if color is not None:
            kwargs["color"] = color
        ax.scatter(group["commissions"], 100 * group["total_return"], **kwargs)
    ax.set_xlabel("Commissions (USDT)")
    ax.legend()
    save_axes(
        ax,
        dest,
        title="Portfolio returns versus commissions",
        ylabel="Return (%)",
    )
    return dest


def plot_action_distribution(
    summary: pd.DataFrame,
    history: pd.DataFrame,
    spec: DiagnosticPlotSpec,
    output_dir: Path,
    *,
    figsize: tuple[float, float] = (11, 6),
) -> Path:
    """Plot stacked percentage shares of selected discrete actions or positions."""
    dest = output_dir / "action_distribution.png"
    if spec.action_mode == "counts":
        columns = [f"action_{i}_count" for i in range(len(spec.action_labels))]
        actions = summary.groupby("experiment")[columns].sum().reindex(list(spec.order))
        actions = actions.div(actions.sum(axis=1), axis=0) * 100
        actions.columns = list(spec.action_labels)
        ax = actions.plot.bar(stacked=True, figsize=figsize)
    elif spec.action_mode == "target_position":
        actions = pd.crosstab(
            history["experiment"],
            history["target_position"],
        ).reindex(
            index=list(spec.order),
            columns=list(spec.target_positions),
            fill_value=0,
        )
        expected_per_exp = spec.expected_transitions // len(spec.order)
        require(
            bool(actions.sum(axis=1).eq(expected_per_exp).all()),
            f"Unexpected transition count per experiment in {spec.study_label}",
        )
        actions = actions.div(actions.sum(axis=1), axis=0) * 100
        actions.columns = list(spec.action_labels)
        ax = actions.plot.bar(stacked=True, figsize=figsize)
        ax.set_ylim(0, 100)
    else:
        raise ValueError(f"Unsupported action_mode: {spec.action_mode!r}")

    save_axes(ax, dest, title=spec.action_title, ylabel="Action share (%)")
    return dest


def plot_exposure(
    overall: pd.DataFrame,
    exposure_columns: Sequence[str],
    exposure_labels: Sequence[str],
    output_dir: Path,
    *,
    figsize: tuple[float, float] = (11, 6),
) -> Path:
    """Plot signed and absolute mean portfolio exposure in percent."""
    dest = output_dir / "exposure.png"
    exposure = 100 * overall[list(exposure_columns)]
    exposure.columns = list(exposure_labels)
    ax = exposure.plot.bar(figsize=figsize)
    save_axes(ax, dest, title="Mean portfolio exposure", ylabel="Exposure (%)")
    return dest


def plot_portfolio_trajectories(
    history: pd.DataFrame,
    order: Sequence[str],
    output_dir: Path,
    *,
    windows: Sequence[str] = DEFAULT_WINDOWS,
    figsize: tuple[float, float] = (14, 10),
    colormap: str | None = None,
    legend_ncol: int = 1,
    legend_fontsize: float | None = None,
) -> Path:
    """Plot 2x2 grid of seed-averaged portfolio trajectories per validation window."""
    dest = output_dir / "portfolio_trajectories.png"
    fig, axes = plt.subplots(2, 2, figsize=figsize)
    for window, ax in zip(windows, axes.flat, strict=True):
        window_rows = history.loc[history["window"] == window]
        for idx, experiment in enumerate(order):
            group = window_rows.loc[window_rows["experiment"] == experiment]
            curve = group.groupby("step")["value_after"].mean()
            curve.loc[0] = INITIAL_PORTFOLIO_VALUE
            curve = curve.sort_index()
            kwargs: dict[str, object] = {"label": experiment}
            color = _series_color(colormap, idx)
            if color is not None:
                kwargs["color"] = color
            ax.plot(curve.index, curve.values, **kwargs)
        ax.axhline(INITIAL_PORTFOLIO_VALUE, color="black", linestyle="--")
        ax.set_title(window)
        ax.set_xlabel("Hourly step")
        ax.set_ylabel("Portfolio value (USDT)")
        legend_kwargs: dict[str, object] = {"ncol": legend_ncol}
        if legend_fontsize is not None:
            legend_kwargs["fontsize"] = legend_fontsize
        ax.legend(**legend_kwargs)

    fig.suptitle("Mean portfolio trajectories by validation window")
    save_figure(fig, dest, dpi=200, zero_line=False)
    return dest


def plot_boxplot_by_experiment(
    frame: pd.DataFrame,
    order: Sequence[str],
    output_path: Path,
    *,
    title: str,
    ylabel: str = "Portfolio return (%)",
    value_col: str = "return_pct",
    figsize: tuple[float, float] = (10, 6),
    dpi: int = 200,
    grid_y: bool = False,
) -> Path:
    """Plot per-experiment return distributions as a box plot."""
    groups = [
        frame.loc[frame["experiment"] == name, value_col].to_numpy() for name in order
    ]
    _, ax = plt.subplots(figsize=figsize)
    ax.boxplot(groups)
    ax.set_xticks(range(1, len(order) + 1), list(order))
    save_axes(
        ax,
        output_path,
        title=title,
        ylabel=ylabel,
        dpi=dpi,
        zero_line=True,
        grid_y=grid_y,
    )
    return output_path


def render_diagnostic_figures(
    spec: DiagnosticPlotSpec,
    *,
    source_dir: Path | None = None,
    output_dir: Path | None = None,
    overwrite: bool = False,
) -> Path:
    """Validate diagnostic CSV inputs and render all 10 study figures atomically.

    Args:
        spec: Declarative specification for the diagnostic study.
        source_dir: Optional override for the directory holding diagnostics CSVs.
        output_dir: Optional override for destination PNG directory.
        overwrite: Allow replacing an existing output directory when ``True``.

    Returns:
        Path to the published figure directory.
    """
    src = source_dir or spec.source_dir
    dest_dir = output_dir or spec.default_output_dir

    summary = pd.read_csv(src / "run_summary.csv")
    global_metrics = pd.read_csv(src / "summary_global.csv")
    windows = pd.read_csv(src / "summary_by_window.csv")
    history = pd.read_csv(src / "transaction_history.csv")

    require(
        len(summary) == spec.expected_runs,
        f"{spec.study_label}: expected {spec.expected_runs} runs, got {len(summary)}",
    )
    require(
        len(global_metrics) == len(spec.order),
        (
            f"{spec.study_label}: expected {len(spec.order)} global rows, "
            f"got {len(global_metrics)}"
        ),
    )
    require(
        len(windows) == spec.expected_windows,
        (
            f"{spec.study_label}: expected {spec.expected_windows} window rows, "
            f"got {len(windows)}"
        ),
    )
    require(
        len(history) == spec.expected_transitions,
        (
            f"{spec.study_label}: expected {spec.expected_transitions} transitions, "
            f"got {len(history)}"
        ),
    )

    overall = global_metrics.set_index("experiment").reindex(list(spec.order))

    base_w = 13 if spec.wide else 10
    med_w = 14 if spec.wide else 11
    wide_w = 15 if spec.wide else 12
    action_w = (
        15 if spec.wide else (12 if spec.action_mode == "target_position" else 11)
    )
    traj_size = (18, 12) if spec.wide else (14, 10)

    with atomic_output_dir(dest_dir, overwrite=overwrite) as staging:
        plot_commissions(overall, staging, figsize=(base_w, 6))
        plot_turnover_by_window(
            windows,
            spec.order,
            staging,
            figsize=(wide_w, 6),
            colormap=spec.colormap,
        )
        plot_max_drawdown(overall, staging, figsize=(base_w, 6))
        plot_hourly_volatility(overall, staging, figsize=(base_w, 6))
        plot_risk_adjusted_returns(overall, staging, figsize=(med_w, 6))
        plot_pnl_decomposition(overall, staging, figsize=(wide_w, 6))
        plot_returns_vs_commissions(
            summary,
            spec.order,
            staging,
            figsize=(base_w, 6),
            colormap=spec.colormap,
        )
        plot_action_distribution(summary, history, spec, staging, figsize=(action_w, 6))
        plot_exposure(
            overall,
            spec.exposure_columns,
            spec.exposure_labels,
            staging,
            figsize=(med_w, 6),
        )
        plot_portfolio_trajectories(
            history,
            spec.order,
            staging,
            figsize=traj_size,
            colormap=spec.colormap,
            legend_ncol=3 if spec.wide else 1,
            legend_fontsize=8 if spec.wide else None,
        )
        figure_count = len(list(staging.glob("*.png")))
        require(
            figure_count == 10,
            f"{spec.study_label}: expected 10 rendered figures, got {figure_count}",
        )

    logger.info("%s financial figures written to %s", spec.study_label, dest_dir)
    print(f"{spec.study_label} FINANCIAL FIGURES OK")
    print("Figures:", len(list(dest_dir.glob("*.png"))))
    return dest_dir


def run_diagnostic_plot_cli(
    spec: DiagnosticPlotSpec,
    description: str,
    argv: Sequence[str] | None = None,
) -> Path:
    """Parse standard CLI options and render a study's 10 diagnostic figures."""
    parser = argparse.ArgumentParser(description=description)
    parser.add_argument(
        "--source-dir",
        type=Path,
        default=None,
        help=(
            "Directory containing diagnostic CSVs (defaults to canonical results path)."
        ),
    )
    add_output_args(parser)
    args = parser.parse_args(argv)
    return render_diagnostic_figures(
        spec,
        source_dir=args.source_dir,
        output_dir=args.output_dir,
        overwrite=args.overwrite,
    )

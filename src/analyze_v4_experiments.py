"""Deterministically regenerate all 28 historical B0-E7 V4 experiment CSVs.

Rebuilds every progressive comparison, summary, paired-gain, ranking,
training-reward, and interaction CSV directly from the 57 raw run directories
(``results/<run>/{config.json,training.csv,validation.csv}``) and verifies
numerical agreement (< 1e-12) against the published reference tables.
"""

from __future__ import annotations

import argparse
import logging
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import pandas as pd

from src.rl_trading.experiments import (
    RESULTS,
    SEEDS,
    add_output_args,
    check_output_target,
    read_json,
    require,
    require_frames_close,
    validate_validation_row,
)

logger = logging.getLogger(__name__)

V4_EXPECTED_STEPS: int = 743
PUBLISHED_COMPARISON: Path = RESULTS / "B0_E1_E2_E3_E4_E5_E6_E7_comparison.csv"

# Ordered historical V4 experiment specifications: (experiment, run_prefix, agent_name).
V4_EXPERIMENTS: tuple[tuple[str, str, str], ...] = (
    ("B0", "B0_cpu", "DQN"),
    ("E1", "E1_ddqn", "DDQN"),
    ("E2", "E2_momentum", "DDQN"),
    ("E3a", "E3a_lr", "DDQN"),
    ("E3b", "E3b_lr", "DDQN"),
    ("E3c", "E3c_lr", "DDQN"),
    ("E3d", "E3d_lr", "DDQN"),
    ("E4a", "E4a_arch", "DDQN"),
    ("E4b", "E4b_arch", "DDQN"),
    ("E4c", "E4c_arch", "DDQN"),
    ("E5a", "E5a_exploration", "DDQN"),
    ("E5b", "E5b_exploration", "DDQN"),
    ("E5c", "E5c_exploration", "DDQN"),
    ("E5d", "E5d_exploration", "DDQN"),
    ("E6a", "E6a_reward", "DDQN"),
    ("E6b", "E6b_reward", "DDQN"),
    ("E6c", "E6c_reward", "DDQN"),
    ("E6d", "E6d_reward", "DDQN"),
    ("E7", "E7_combination", "DDQN"),
)

EXPERIMENT_PREFIX: dict[str, str] = {exp: prefix for exp, prefix, _ in V4_EXPERIMENTS}
EXPERIMENT_AGENT: dict[str, str] = {exp: agent for exp, _, agent in V4_EXPERIMENTS}

BASE_VALIDATION_COLS: tuple[str, ...] = (
    "agent",
    "seed",
    "portfolio_return",
    "market_return",
    "excess_return",
    "steps",
    "total_reward",
    "action_changes",
    "terminated",
    "truncated",
    "action_0_count",
    "action_1_count",
    "action_2_count",
    "action_3_count",
    "action_4_count",
)

# Historical progressive waves matching the 28 published CSVs in results/.
PROGRESSIVE_STAGES: tuple[dict[str, Any], ...] = (
    {
        "stem": "B0_E1",
        "tag": None,
        "blocks": (("B0", "E1"),),
        "extra_cols": (),
    },
    {
        "stem": "B0_E1_E2",
        "tag": None,
        "blocks": (("B0", "E1", "E2"),),
        "extra_cols": (),
    },
    {
        "stem": "B0_E1_E2_E3",
        "tag": "E3",
        "blocks": (("B0", "E1", "E2", "E3a", "E3b", "E3c", "E3d"),),
        "extra_cols": ("lr",),
    },
    {
        "stem": "B0_E1_E2_E3_E4",
        "tag": "E4",
        "blocks": (
            ("B0", "E1", "E2", "E3a", "E3b", "E3c", "E3d"),
            ("E4a", "E4b", "E4c"),
        ),
        "extra_cols": ("lr", "hidden_size"),
    },
    {
        "stem": "B0_E1_E2_E3_E4_E5",
        "tag": "E5",
        "blocks": (
            ("B0", "E1", "E2", "E3a", "E3b", "E3c", "E3d"),
            ("E4a", "E4b", "E4c"),
            ("E5a", "E5b", "E5c", "E5d"),
        ),
        "extra_cols": ("lr", "hidden_size", "epsilon_decay_steps", "epsilon_min"),
    },
    {
        "stem": "B0_E1_E2_E3_E4_E5_E6",
        "tag": "E6",
        "blocks": (
            ("B0", "E1", "E2", "E3a", "E3b", "E3c", "E3d"),
            ("E4a", "E4b", "E4c"),
            ("E5a", "E5b", "E5c", "E5d"),
            ("E6a", "E6b", "E6c", "E6d"),
        ),
        "extra_cols": (
            "lr",
            "hidden_size",
            "epsilon_decay_steps",
            "epsilon_min",
            "turnover_penalty",
        ),
    },
    {
        "stem": "B0_E1_E2_E3_E4_E5_E6_E7",
        "tag": "E7",
        "blocks": (
            ("B0", "E1", "E2", "E3a", "E3b", "E3c", "E3d"),
            ("E4a", "E4b", "E4c"),
            ("E5a", "E5b", "E5c", "E5d"),
            ("E6a", "E6b", "E6c", "E6d"),
            ("E7",),
        ),
        "extra_cols": (
            "lr",
            "hidden_size",
            "epsilon_decay_steps",
            "epsilon_min",
            "turnover_penalty",
        ),
    },
)


def load_v4_run_row(
    experiment: str,
    seed: int,
    *,
    results_root: Path = RESULTS,
) -> dict[str, Any]:
    """Load and validate one raw B0-E7 V4 run from config and validation CSV."""
    prefix = EXPERIMENT_PREFIX[experiment]
    agent_name = EXPERIMENT_AGENT[experiment]
    run_id = f"{prefix}_seed{seed}"
    folder = results_root / run_id

    config = read_json(folder / "config.json")
    require(int(config["seed"]) == seed, f"Config seed mismatch for {run_id}")

    validation = pd.read_csv(folder / "validation.csv")
    selected = validation.loc[validation["agent"] == agent_name]
    require(len(selected) == 1, f"Expected 1 {agent_name} row in {run_id}")
    row = selected.iloc[0].to_dict()
    validate_validation_row(
        row,
        run_id=run_id,
        seed=seed,
        expected_steps=V4_EXPECTED_STEPS,
        n_actions=5,
    )

    return {
        **{col: row[col] for col in BASE_VALIDATION_COLS},
        "experiment": experiment,
        "lr": float(config["lr"]),
        "hidden_size": int(config["hidden_size"]),
        "epsilon_decay_steps": int(config["epsilon_decay_steps"]),
        "epsilon_min": float(config["epsilon_min"]),
        "turnover_penalty": float(config.get("turnover_penalty", 0.0)),
    }


def load_all_v4_runs(
    results_root: Path = RESULTS,
) -> dict[tuple[str, int], dict[str, Any]]:
    """Load all 57 historical B0-E7 V4 run records keyed by ``(experiment, seed)``."""
    records: dict[tuple[str, int], dict[str, Any]] = {}
    for experiment, _, _ in V4_EXPERIMENTS:
        for seed in SEEDS:
            records[(experiment, seed)] = load_v4_run_row(
                experiment,
                seed,
                results_root=results_root,
            )
    require(len(records) == 57, f"Expected 57 B0-E7 V4 runs, got {len(records)}")
    return records


def build_stage_comparison(
    records: dict[tuple[str, int], dict[str, Any]],
    blocks: Sequence[Sequence[str]],
    extra_cols: Sequence[str],
) -> pd.DataFrame:
    """Assemble one progressive stage comparison table in exact historical row order."""
    cols = [*BASE_VALIDATION_COLS, "experiment", *extra_cols]
    rows: list[dict[str, Any]] = []
    for block in blocks:
        for seed in SEEDS:
            for experiment in block:
                full_row = records[(experiment, seed)]
                rows.append({col: full_row[col] for col in cols})
    return pd.DataFrame(rows, columns=cols)


def build_stage_summary(comparison: pd.DataFrame) -> pd.DataFrame:
    """Compute MultiIndex summary statistics matching historical ``*_summary.csv``."""
    return comparison.groupby("experiment")[
        ["portfolio_return", "excess_return", "action_changes"]
    ].agg(["mean", "std", "min", "max"])


def build_gains_vs_e1(
    comparison: pd.DataFrame,
    experiment_order: Sequence[str],
) -> pd.DataFrame:
    """Compute per-seed return gains versus E1 in percentage points."""
    pivoted = comparison.pivot(
        index="seed",
        columns="experiment",
        values="portfolio_return",
    )[list(experiment_order)]
    return (pivoted.subtract(pivoted["E1"], axis=0) * 100.0).copy()


def build_ranking(comparison: pd.DataFrame) -> pd.DataFrame:
    """Rank experiments by mean V4 portfolio return in percentage points."""
    return (
        comparison.groupby("experiment")["portfolio_return"]
        .agg(["mean", "std", "min", "max"])
        .mul(100.0)
        .sort_values("mean", ascending=False)
    )


def build_e6_training_rewards(results_root: Path = RESULTS) -> pd.DataFrame:
    """Aggregate shaped, unshaped, and turnover-penalty reward totals for E6a-E6d."""
    rows: list[dict[str, Any]] = []
    for seed in SEEDS:
        for experiment in ("E6a", "E6b", "E6c", "E6d"):
            folder = results_root / f"{EXPERIMENT_PREFIX[experiment]}_seed{seed}"
            config = read_json(folder / "config.json")
            training = pd.read_csv(folder / "training.csv")
            rows.append(
                {
                    "experiment": experiment,
                    "seed": seed,
                    "turnover_penalty": float(config["turnover_penalty"]),
                    "training_reward": float(training["total_reward"].sum()),
                    "unshaped_reward": float(training["unshaped_reward"].sum()),
                    "penalty_total": float(training["total_turnover_penalty"].sum()),
                }
            )
    return pd.DataFrame(rows)


def build_all_v4_tables(
    results_root: Path = RESULTS,
) -> dict[str, tuple[pd.DataFrame, bool]]:
    """Build all 28 B0-E7 historical DataFrames mapped to ``(df, save_index)``.

    Args:
        results_root: Directory containing the 57 raw B0-E7 run folders.

    Returns:
        Mapping from CSV filename to ``(DataFrame, include_index_flag)``.
    """
    records = load_all_v4_runs(results_root)
    tables: dict[str, tuple[pd.DataFrame, bool]] = {}

    for stage in PROGRESSIVE_STAGES:
        stem: str = stage["stem"]
        tag: str | None = stage["tag"]
        blocks: tuple[tuple[str, ...], ...] = stage["blocks"]
        extra_cols: tuple[str, ...] = stage["extra_cols"]
        exp_order = [exp for block in blocks for exp in block]

        comparison = build_stage_comparison(records, blocks, extra_cols)
        summary = build_stage_summary(comparison)
        tables[f"{stem}_comparison.csv"] = (comparison, False)
        tables[f"{stem}_summary.csv"] = (summary, True)

        if stem == "B0_E1":
            piv = comparison.pivot(
                index="seed", columns="experiment", values="portfolio_return"
            )[["B0", "E1"]].copy()
            piv["improvement_pp"] = (piv["E1"] - piv["B0"]) * 100.0
            tables["B0_E1_paired.csv"] = (piv, True)
        elif stem == "B0_E1_E2":
            piv = comparison.pivot(
                index="seed", columns="experiment", values="portfolio_return"
            )[["B0", "E1", "E2"]].copy()
            piv["E1_vs_B0_pp"] = (piv["E1"] - piv["B0"]) * 100.0
            piv["E2_vs_E1_pp"] = (piv["E2"] - piv["E1"]) * 100.0
            piv["E2_vs_B0_pp"] = (piv["E2"] - piv["B0"]) * 100.0
            tables["B0_E1_E2_paired.csv"] = (piv, True)

        if tag is not None:
            gains = build_gains_vs_e1(comparison, exp_order)
            ranking = build_ranking(comparison)
            tables[f"{tag}_gains_vs_E1.csv"] = (gains, True)
            tables[f"{tag}_ranking.csv"] = (ranking, True)
            if tag == "E6":
                tables["E6_training_rewards.csv"] = (
                    build_e6_training_rewards(results_root),
                    False,
                )
            elif tag == "E7":
                interaction = pd.DataFrame(
                    {
                        "interaction_percentage_points": (
                            gains["E7"] - (gains["E3c"] + gains["E5d"])
                        )
                    },
                    index=gains.index,
                )
                tables["E7_interaction.csv"] = (interaction, True)

    require(
        len(tables) == 28, f"Expected 28 generated V4 CSV tables, got {len(tables)}"
    )
    return tables


def verify_against_published(
    tables: dict[str, tuple[pd.DataFrame, bool]],
    *,
    published_dir: Path = RESULTS,
    atol: float = 1e-12,
) -> None:
    """Verify regenerated B0-E7 tables agree with published CSVs within ``atol``."""
    published_cmp_path = published_dir / "B0_E1_E2_E3_E4_E5_E6_E7_comparison.csv"
    if not published_cmp_path.is_file():
        logger.warning(
            "Published reference %s absent; skipping comparison check.",
            published_cmp_path,
        )
        return

    published_cmp = pd.read_csv(published_cmp_path)
    regenerated_cmp = tables["B0_E1_E2_E3_E4_E5_E6_E7_comparison.csv"][0]
    require_frames_close(
        regenerated_cmp,
        published_cmp,
        atol=atol,
        rtol=1e-12,
        context="B0_E1_E2_E3_E4_E5_E6_E7_comparison.csv vs published",
    )


def regenerate_v4_experiments(
    *,
    output_dir: Path | None = None,
    overwrite: bool = False,
    results_root: Path = RESULTS,
    verify_published: bool = True,
) -> Path:
    """Regenerate all 28 B0-E7 historical CSVs deterministically into ``output_dir``."""
    dest_dir = output_dir or RESULTS
    tables = build_all_v4_tables(results_root)
    if verify_published:
        verify_against_published(tables, published_dir=results_root)

    for filename in tables:
        check_output_target(dest_dir / filename, overwrite=overwrite)

    dest_dir.mkdir(parents=True, exist_ok=True)
    for filename, (frame, include_index) in tables.items():
        frame.to_csv(dest_dir / filename, index=include_index)

    logger.info("Regenerated %d historical B0-E7 CSVs into %s", len(tables), dest_dir)
    print(f"V4 B0-E7 REGENERATION OK ({len(tables)} CSV files): {dest_dir}")
    return dest_dir


def main(argv: Sequence[str] | None = None) -> Path:
    """Parse CLI options and deterministically regenerate all 28 B0-E7 V4 CSVs."""
    parser = argparse.ArgumentParser(description=__doc__)
    add_output_args(parser)
    parser.add_argument(
        "--results-root",
        type=Path,
        default=RESULTS,
        help="Root directory containing the 57 raw B0-E7 run folders.",
    )
    parser.add_argument(
        "--skip-verify",
        action="store_true",
        help="Skip numerical verification against published reference CSVs.",
    )
    args = parser.parse_args(argv)
    return regenerate_v4_experiments(
        output_dir=args.output_dir,
        overwrite=args.overwrite,
        results_root=args.results_root,
        verify_published=not args.skip_verify,
    )


if __name__ == "__main__":
    main()

"""Shared utilities for RL trading config, I/O, preprocessing, stats, and analytics.

Re-exports lightweight core modules eagerly (:mod:`src.rl_trading.config`,
:mod:`src.rl_trading.io`, :mod:`src.rl_trading.preprocessing`,
:mod:`src.rl_trading.stats`, and :mod:`src.rl_trading.stress_test`).

Unified analytics submodules with heavier optional runtime dependencies
(``torch``, ``matplotlib``, ``gym-trading-env``) are imported directly on demand
to avoid eager backend initialization and circular imports:

- :mod:`src.rl_trading.experiments`: study registries, schema-tolerant run
  loaders, paired multi-seed aggregation, and CLI output helpers.
- :mod:`src.rl_trading.diagnostics`: unified transaction-level financial
  diagnostics replay engine for E8-E11 studies.
- :mod:`src.rl_trading.plotting`: headless Matplotlib plotting primitives and
  the 10-figure financial diagnostics report suite.
"""

from __future__ import annotations

from src.rl_trading.config import (
    ACTION_LABELS,
    BORROW_INTEREST_RATE,
    DATA,
    DEFAULT_CONFIG,
    EPSILON_DECAY_STEPS,
    EPSILON_MIN,
    EVAL,
    FIGURES,
    FINAL_CONFIG,
    FINAL_MODEL_SHA256,
    LEARNING_STARTS,
    MODELS,
    POSITIONS,
    PROCESSED,
    RESULTS,
    ROOT,
    SCHEMA_VERSION,
    SEEDS,
    TRADING_FEES,
    TRAIN_FREQ,
    WINDOWS,
    WindowSpec,
)
from src.rl_trading.io import (
    atomic_output_dir,
    read_json,
    require,
    sha256_file,
    verify_protected_files,
    write_json,
)
from src.rl_trading.preprocessing import (
    LOG_SPREAD_FEATURES,
    CausalObservationNormalizer,
    compute_log_spread_features,
)
from src.rl_trading.stats import (
    annualized_sharpe,
    annualized_sortino,
    block_bootstrap_ci,
    calmar_ratio,
    deflated_sharpe_ratio,
    holm_bonferroni,
    max_drawdown,
    paired_wilcoxon_test,
)
from src.rl_trading.stress_test import (
    DEFAULT_FEE_TIERS_BPS,
    DEFAULT_PERP_FUNDING_8H,
    RealisticPortfolio,
    StressScenario,
    default_stress_scenarios,
    replay_trajectory,
    stress_test_agent,
    stress_test_history,
    summarize_stress_results,
)

__all__ = [
    "ACTION_LABELS",
    "BORROW_INTEREST_RATE",
    "DATA",
    "DEFAULT_CONFIG",
    "DEFAULT_FEE_TIERS_BPS",
    "DEFAULT_PERP_FUNDING_8H",
    "EPSILON_DECAY_STEPS",
    "EPSILON_MIN",
    "EVAL",
    "FIGURES",
    "FINAL_CONFIG",
    "FINAL_MODEL_SHA256",
    "LEARNING_STARTS",
    "LOG_SPREAD_FEATURES",
    "MODELS",
    "POSITIONS",
    "PROCESSED",
    "RESULTS",
    "ROOT",
    "SCHEMA_VERSION",
    "SEEDS",
    "TRADING_FEES",
    "TRAIN_FREQ",
    "WINDOWS",
    "CausalObservationNormalizer",
    "RealisticPortfolio",
    "StressScenario",
    "WindowSpec",
    "annualized_sharpe",
    "annualized_sortino",
    "atomic_output_dir",
    "block_bootstrap_ci",
    "calmar_ratio",
    "compute_log_spread_features",
    "default_stress_scenarios",
    "deflated_sharpe_ratio",
    "holm_bonferroni",
    "max_drawdown",
    "paired_wilcoxon_test",
    "read_json",
    "replay_trajectory",
    "require",
    "sha256_file",
    "stress_test_agent",
    "stress_test_history",
    "summarize_stress_results",
    "verify_protected_files",
    "write_json",
]

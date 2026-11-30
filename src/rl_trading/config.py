"""Single source of truth for repository paths, MDP constants, and defaults."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

# Schema version for V2 configuration and diagnostic outputs.
SCHEMA_VERSION: int = 2

# Canonical repository layout anchored at the repository root.
ROOT: Path = Path(__file__).resolve().parents[2]
DATA: Path = ROOT / "data"
PROCESSED: Path = DATA / "processed"
RESULTS: Path = ROOT / "results"
MODELS: Path = ROOT / "models"
FIGURES: Path = ROOT / "figures"
EVAL: Path = ROOT / "eval"

# Official course MDP market parameters (BTC/USDT 1h candles).
POSITIONS: list[float] = [-1, 0, 0.5, 1, 2]
ACTION_LABELS: dict[float, str] = {
    -1: "Short (-1x)",
    0: "Cash (0x)",
    0.5: "Half Long (0.5x)",
    1: "Long (1x)",
    2: "Leveraged Long (2x)",
}
TRADING_FEES: float = 0.0001  # 1 bps per trade (fractional commission rate)
BORROW_INTEREST_RATE: float = 0.000003  # 0.0003% per hour (~2.63% APR)

# Official chronological timeline (all end dates are exclusive, UTC).
TRAIN_START: str = "2025-08-17"
FINAL_TRAIN_END_EXCLUSIVE: str = "2026-08-17"
EVAL_START: str = "2026-08-17"
EVAL_END_EXCLUSIVE: str = "2026-09-17"
FINAL_TRAIN_OBSERVATIONS: int = 8760
EVAL_OBSERVATIONS: int = 744


@dataclass(frozen=True)
class WindowSpec:
    """Chronological expanding-window split boundaries and expected candle counts."""

    train_start: str
    validation_start: str
    validation_end_exclusive: str
    train_steps: int
    validation_steps: int


WINDOWS: dict[str, WindowSpec] = {
    "V1": WindowSpec("2025-08-17", "2026-04-17", "2026-05-17", 5832, 720),
    "V2": WindowSpec("2025-08-17", "2026-05-17", "2026-06-17", 6552, 744),
    "V3": WindowSpec("2025-08-17", "2026-06-17", "2026-07-17", 7296, 720),
    "V4": WindowSpec("2025-08-17", "2026-07-17", "2026-08-17", 8016, 744),
}

# Reproducibility seeds used across all multi-seed experiments.
SEEDS: tuple[int, ...] = (42, 43, 44)

# Historical E1-E11 default DQN / Double DQN training hyperparameters.
DEFAULT_CONFIG: dict[str, Any] = {
    "hidden_size": 128,
    "lr": 0.0001,
    "gamma": 0.99,
    "batch_size": 64,
    "buffer_size": 50000,
    "target_update_freq": 250,
}

LEARNING_STARTS: int = 1000
TRAIN_FREQ: int = 4
EPSILON_DECAY_STEPS: int = 40000
EPSILON_MIN: float = 0.05

# Frozen official academic submission (E5d DDQN, seed 42, 12-month train).
FINAL_MODEL_SHA256: str = (
    "a83a1791aa4244b8d1bbe291243dc65f24bf48e8e655af643559ad5e12cec3a6"
)
FINAL_CONFIG: dict[str, Any] = {
    "hidden_size": 128,
    "lr": 0.0001,
    "gamma": 0.99,
    "batch_size": 64,
    "buffer_size": 50000,
    "target_update_freq": 250,
    "algorithm": "ddqn",
    "feature_set": "base",
    "seed": 42,
    "steps": 80000,
    "device": "cpu",
    "learning_starts": 1000,
    "train_freq": 4,
    "epsilon_decay_steps": 40000,
    "epsilon_min": 0.10,
    "turnover_penalty": 0.0,
    "training_mode": "final",
    "train_start": TRAIN_START,
    "train_end_exclusive": FINAL_TRAIN_END_EXCLUSIVE,
    "train_observations": FINAL_TRAIN_OBSERVATIONS,
}

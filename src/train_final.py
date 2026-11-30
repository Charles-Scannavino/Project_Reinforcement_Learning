"""Train the selected E5d Double DQN agent on the full 12-month training split.

Runs under strict ``final_training=True`` protection without touching official
evaluation data. Frozen publication artifacts under ``results/final/`` are never
overwritten unless ``--publish-final`` is passed explicitly.
"""

from __future__ import annotations

import argparse
import logging
import os
import shutil
import tempfile
from collections.abc import Sequence
from pathlib import Path

from src.rl_trading.config import MODELS, RESULTS
from src.rl_trading.io import require, sha256_file
from src.train import main as train_main

LOGGER = logging.getLogger(__name__)
FINAL_SEED: int = 42

FINAL_ARGS: list[str] = [
    "--algorithm",
    "ddqn",
    "--feature-set",
    "base",
    "--lr",
    "0.0001",
    "--hidden-size",
    "128",
    "--epsilon-decay-steps",
    "40000",
    "--epsilon-min",
    "0.10",
    "--turnover-penalty",
    "0",
    "--device",
    "cpu",
    "--seed",
    str(FINAL_SEED),
]


def _atomic_copy(src: Path, dst: Path) -> None:
    """Atomically copy ``src`` to ``dst`` via a sibling temporary file."""
    dst.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=f".{dst.name}.tmp-", dir=dst.parent)
    tmp_path = Path(tmp_name)
    try:
        os.close(fd)
        shutil.copy2(src, tmp_path)
        os.replace(tmp_path, dst)
    except BaseException:
        tmp_path.unlink(missing_ok=True)
        raise


def _atomic_write_text(dst: Path, content: str) -> None:
    """Atomically write UTF-8 text to ``dst`` via a sibling temporary file."""
    dst.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=f".{dst.name}.tmp-", dir=dst.parent)
    tmp_path = Path(tmp_name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(content)
        os.replace(tmp_path, dst)
    except BaseException:
        tmp_path.unlink(missing_ok=True)
        raise


def publish_final_weights(run_id: str) -> str:
    """Atomically publish trained weights and SHA-256 into ``results/final/``.

    Args:
        run_id: Run identifier whose ``models/<run_id>/dqn.pt`` should be published.

    Returns:
        Lowercase SHA-256 hex digest of the published checkpoint.
    """
    source = MODELS / run_id / "dqn.pt"
    require(source.is_file(), f"Trained checkpoint not found: {source}")

    dest_model = RESULTS / "final" / "dqn.pt"
    dest_hash = RESULTS / "final" / "model_sha256.txt"
    _atomic_copy(source, dest_model)
    digest = sha256_file(dest_model)
    _atomic_write_text(dest_hash, f"{digest}\n")
    LOGGER.info("Published %s (SHA-256: %s)", dest_model, digest)
    return digest


def build_parser() -> argparse.ArgumentParser:
    """Build the CLI argument parser for final model training."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--smoke",
        action="store_true",
        help="Run a short 1,200-step technical training check instead of 80,000 steps.",
    )
    parser.add_argument(
        "--publish-final",
        action="store_true",
        help=(
            "Atomically copy trained weights into results/final/dqn.pt and update "
            "results/final/model_sha256.txt (disabled by default to protect frozen "
            "academic artifacts; forbidden with --smoke)."
        ),
    )
    return parser


def main(argv: Sequence[str] | None = None) -> None:
    """Launch protected final training and optionally publish final weights."""
    if not logging.getLogger().handlers:
        logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")

    args = build_parser().parse_args(argv)
    if args.publish_final and args.smoke:
        raise ValueError("--publish-final cannot be combined with --smoke")

    budget = 1200 if args.smoke else 80000
    run_id = "final_smoke_seed42" if args.smoke else "final"

    train_main(
        [
            *FINAL_ARGS,
            "--steps",
            str(budget),
            "--run-id",
            run_id,
        ],
        final_training=True,
    )

    if args.publish_final:
        publish_final_weights(run_id)


if __name__ == "__main__":
    main()

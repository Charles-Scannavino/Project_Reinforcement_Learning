"""Train the selected E5d agent without official evaluation."""

import argparse

from src.train import main as train_main

FINAL_SEED = 42

FINAL_ARGS = [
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


def main(argv=None):
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--smoke",
        action="store_true",
        help="Run a short technical training check",
    )

    args = parser.parse_args(argv)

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


if __name__ == "__main__":
    main()

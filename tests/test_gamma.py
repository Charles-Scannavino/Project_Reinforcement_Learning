"""Verify discount factor configuration and final training protection."""

import json

import pytest

from src import train


class StopBeforeEnvironment(Exception):
    pass


@pytest.mark.parametrize(
    "gamma",
    [-0.1, 1.1, float("nan"), float("inf"), float("-inf")],
)
def test_invalid_gamma(gamma):
    with pytest.raises(ValueError, match="Invalid discount factor"):
        train.main(
            [
                "--run-id",
                "invalid_gamma",
                f"--gamma={gamma}",
            ]
        )


@pytest.mark.parametrize("gamma", [0.90, 0.95, 0.98, 0.995])
def test_final_gamma_protection(gamma):
    with pytest.raises(
        ValueError,
        match="Final training requires historical gamma",
    ):
        train.main(
            [
                "--run-id",
                "invalid_final_gamma",
                "--gamma",
                str(gamma),
            ],
            final_training=True,
        )


@pytest.mark.parametrize(
    ("gamma", "expected"),
    [
        (None, 0.99),
        (0.90, 0.90),
        (0.95, 0.95),
        (0.98, 0.98),
        (0.995, 0.995),
    ],
)
def test_gamma_saved_in_config(monkeypatch, tmp_path, gamma, expected):
    monkeypatch.setattr(train, "ROOT", tmp_path)

    def stop_environment(*args, **kwargs):
        raise StopBeforeEnvironment

    monkeypatch.setattr(train, "make_env", stop_environment)

    argv = [
        "--algorithm",
        "ddqn",
        "--run-id",
        "gamma_test",
        "--steps",
        "1200",
    ]

    if gamma is not None:
        argv.extend(["--gamma", str(gamma)])

    with pytest.raises(StopBeforeEnvironment):
        train.main(argv)

    path = tmp_path / "results" / "gamma_test" / "config.json"

    config = json.loads(path.read_text(encoding="utf-8"))

    assert config["gamma"] == expected
    assert train.CONFIG["gamma"] == 0.99


def test_final_default_gamma(monkeypatch, tmp_path):
    monkeypatch.setattr(train, "ROOT", tmp_path)

    def stop_environment():
        raise StopBeforeEnvironment

    monkeypatch.setattr(
        train,
        "make_final_train_env",
        stop_environment,
    )

    with pytest.raises(StopBeforeEnvironment):
        train.main(
            [
                "--algorithm",
                "ddqn",
                "--run-id",
                "final_gamma_test",
                "--steps",
                "1200",
            ],
            final_training=True,
        )

    path = tmp_path / "results" / "final_gamma_test" / "config.json"

    config = json.loads(path.read_text(encoding="utf-8"))

    assert config["gamma"] == 0.99
    assert config["training_mode"] == "final"

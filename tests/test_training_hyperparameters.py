"""Tests for configurable training hyperparameters."""

import json

import pytest

from src import train


class StopBeforeEnvironment(Exception):
    pass


@pytest.mark.parametrize(
    ("flag", "value"),
    [
        ("--buffer-size", "0"),
        ("--buffer-size", "-1"),
        ("--batch-size", "0"),
        ("--batch-size", "-1"),
        ("--target-update-freq", "0"),
        ("--target-update-freq", "-1"),
        ("--train-freq", "0"),
        ("--train-freq", "-1"),
    ],
)
def test_invalid_hyperparameter(flag, value):
    with pytest.raises(ValueError, match="Invalid training hyperparameters"):
        train.main(
            [
                "--run-id",
                "invalid",
                flag,
                value,
            ]
        )


def test_batch_exceeds_capacity():
    with pytest.raises(ValueError, match="Batch size exceeds buffer capacity"):
        train.main(
            [
                "--run-id",
                "invalid_batch",
                "--buffer-size",
                "32",
                "--batch-size",
                "64",
            ]
        )


def test_no_optimizer_updates():
    with pytest.raises(ValueError, match="permits no optimizer updates"):
        train.main(
            [
                "--run-id",
                "invalid_schedule",
                "--steps",
                "1200",
                "--train-freq",
                "2000",
            ]
        )


@pytest.mark.parametrize(
    ("flag", "value"),
    [
        ("--buffer-size", "10000"),
        ("--buffer-size", "25000"),
        ("--buffer-size", "100000"),
        ("--batch-size", "32"),
        ("--batch-size", "128"),
        ("--batch-size", "256"),
        ("--target-update-freq", "100"),
        ("--target-update-freq", "500"),
        ("--target-update-freq", "1000"),
        ("--train-freq", "1"),
        ("--train-freq", "8"),
    ],
)
def test_final_hyperparameter_protection(flag, value):
    with pytest.raises(
        ValueError,
        match="Final training requires historical hyperparameters",
    ):
        train.main(
            ["--run-id", "invalid_final", flag, value],
            final_training=True,
        )


@pytest.mark.parametrize(
    ("steps", "freq", "batch", "expected"),
    [
        (80000, 1, 64, 79001),
        (80000, 4, 64, 19751),
        (80000, 8, 64, 9876),
        (1200, 1, 64, 201),
        (1200, 4, 64, 51),
        (1200, 8, 64, 26),
        (1200, 4, 1100, 26),
        (1200, 4, 1201, 0),
        (1200, 2000, 64, 0),
    ],
)
def test_planned_updates(steps, freq, batch, expected):
    assert train.planned_updates(steps, freq, batch) == expected


@pytest.mark.parametrize(
    ("freq", "batch"),
    [(0, 64), (-1, 64), (4, 0), (4, -1)],
)
def test_invalid_update_schedule(freq, batch):
    with pytest.raises(ValueError, match="Invalid update schedule"):
        train.planned_updates(1200, freq, batch)


@pytest.mark.parametrize(
    ("flag", "key", "value"),
    [
        ("--buffer-size", "buffer_size", 10000),
        ("--buffer-size", "buffer_size", 25000),
        ("--buffer-size", "buffer_size", 100000),
        ("--batch-size", "batch_size", 32),
        ("--batch-size", "batch_size", 128),
        ("--batch-size", "batch_size", 256),
        ("--target-update-freq", "target_update_freq", 100),
        ("--target-update-freq", "target_update_freq", 500),
        ("--target-update-freq", "target_update_freq", 1000),
        ("--train-freq", "train_freq", 1),
        ("--train-freq", "train_freq", 8),
    ],
)
def test_configuration_saved(monkeypatch, tmp_path, flag, key, value):
    monkeypatch.setattr(train, "ROOT", tmp_path)

    def stop(*args, **kwargs):
        raise StopBeforeEnvironment

    monkeypatch.setattr(train, "make_env", stop)

    with pytest.raises(StopBeforeEnvironment):
        train.main(
            [
                "--algorithm",
                "ddqn",
                "--run-id",
                "config_test",
                "--steps",
                "1200",
                flag,
                str(value),
            ]
        )

    config = json.loads(
        (tmp_path / "results/config_test/config.json").read_text(encoding="utf-8")
    )

    historical = {
        "buffer_size": 50000,
        "batch_size": 64,
        "target_update_freq": 250,
        "train_freq": 4,
    }

    historical[key] = value

    for name, expected in historical.items():
        assert config[name] == expected

    assert train.CONFIG["buffer_size"] == 50000
    assert train.CONFIG["batch_size"] == 64
    assert train.CONFIG["target_update_freq"] == 250
    assert train.TRAIN_FREQ == 4


@pytest.mark.parametrize("final_training", [False, True])
def test_historical_defaults(monkeypatch, tmp_path, final_training):
    monkeypatch.setattr(train, "ROOT", tmp_path)

    def stop(*args, **kwargs):
        raise StopBeforeEnvironment

    monkeypatch.setattr(train, "make_env", stop)
    monkeypatch.setattr(train, "make_final_train_env", stop)

    with pytest.raises(StopBeforeEnvironment):
        train.main(
            ["--run-id", "historical", "--steps", "1200"],
            final_training=final_training,
        )

    config = json.loads(
        (tmp_path / "results/historical/config.json").read_text(encoding="utf-8")
    )

    assert config["buffer_size"] == 50000
    assert config["batch_size"] == 64
    assert config["target_update_freq"] == 250
    assert config["train_freq"] == 4


@pytest.mark.parametrize(
    ("frequency", "expected"),
    [(1, 201), (4, 51), (8, 26)],
)
def test_per_schedule(monkeypatch, tmp_path, frequency, expected):
    monkeypatch.setattr(train, "ROOT", tmp_path)

    def stop(*args, **kwargs):
        raise StopBeforeEnvironment

    monkeypatch.setattr(train, "make_env", stop)

    with pytest.raises(StopBeforeEnvironment):
        train.main(
            [
                "--algorithm",
                "ddqn",
                "--replay",
                "per",
                "--run-id",
                "per_schedule",
                "--steps",
                "1200",
                "--train-freq",
                str(frequency),
            ]
        )

    config = json.loads(
        (tmp_path / "results/per_schedule/config.json").read_text(encoding="utf-8")
    )

    assert config["per_updates"] == expected

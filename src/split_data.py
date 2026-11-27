"""Create chronological training and validation datasets."""

from pathlib import Path

import pandas as pd


def main():
    root = Path(__file__).resolve().parents[1]
    folder = root / "data" / "processed"

    train = pd.read_pickle(folder / "train.pkl")

    split_date = pd.Timestamp("2026-07-17", tz="UTC")
    start = pd.Timestamp("2025-08-17", tz="UTC")
    end = pd.Timestamp("2026-08-17", tz="UTC")

    expected = pd.date_range(start, end, freq="h", inclusive="left")
    assert train.index.equals(expected)

    train_inner = train.loc[train.index < split_date].copy()
    validation = train.loc[train.index >= split_date].copy()

    assert len(train_inner) == 8016
    assert len(validation) == 744
    assert train_inner.index.max() < validation.index.min()

    train_inner.to_pickle(folder / "train_inner.pkl")
    validation.to_pickle(folder / "validation.pkl")

    print("Training:", len(train_inner))
    print("Start:", train_inner.index.min())
    print("End:", train_inner.index.max())

    print("Validation:", len(validation))
    print("Start:", validation.index.min())
    print("End:", validation.index.max())

    print("DATA SPLIT OK")


if __name__ == "__main__":
    main()

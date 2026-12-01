"""Comparer les ensembles aux trois candidats E15 sur les mêmes blocs internes."""

import itertools

import numpy as np
import pandas as pd

from src.rl_trading.io import atomic_output_dir, require
from src.run_combined_experiment import ROOT
from studies.analyze_frozen import describe
from studies.combined_audit import SEEDS, WINDOWS
from studies.combined_stats import METRICS

E15 = (("00000", "combine"), ("11010", "seuil"), ("00000", "confirmation"))
BLOCK = ["window", "seed"]


def compare(groups, candidates):
    pairs = []
    for (members, method), group in groups.groupby(["members", "method"]):
        for code, rule in E15:
            ref = candidates.loc[
                (candidates.members == code) & (candidates.method == rule)
            ]
            paired = group.merge(
                ref[BLOCK + METRICS],
                on=BLOCK,
                validate="one_to_one",
                suffixes=("", "_ref"),
            )
            require(
                set(zip(paired.window, paired.seed, strict=True))
                == set(itertools.product(WINDOWS, SEEDS)),
                "Grille appariée incomplète",
            )
            for key in METRICS:
                delta = paired[key] - paired[f"{key}_ref"]
                paired[f"delta_{key}"] = delta.mask(delta.abs() <= 1e-9, 0)
            paired["ensemble"] = f"{members}/{method}"
            paired["candidat_e15"] = f"{code}/{rule}"
            pairs.append(paired)
    result = pd.concat(pairs, ignore_index=True)
    require(
        len(result) == 144 and np.isfinite(result[METRICS]).all().all(),
        "Paires E15/E16",
    )
    return result


def main():
    root = ROOT / "results"
    data = [
        pd.read_csv(
            root / f"{phase}_frozen/analysis/episodes.csv", dtype={"members": str}
        )
        for phase in ("e16", "e15")
    ]
    paired = compare(*data)
    keys = ["ensemble", "candidat_e15"]
    with atomic_output_dir(root / "e16_frozen" / "comparaison_e15") as out:
        paired.to_csv(out / "paires.csv", index=False)
        for name, extra in (
            ("global", []),
            ("fenetre", ["window"]),
            ("graine", ["seed"]),
        ):
            describe(paired, keys + extra).to_csv(out / f"{name}.csv", index=False)


if __name__ == "__main__":
    main()

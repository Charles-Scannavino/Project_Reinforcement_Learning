import pandas as pd
import pytest

from studies import close_dueling_e17 as audit


def test_missing_financial_measure_rejected(tmp_path, monkeypatch):
    pairs = pd.read_csv(audit.DEST / "paires.csv").drop(columns="interest_effect_usdt")
    pairs.to_csv(tmp_path / "paires.csv", index=False)
    monkeypatch.setattr(audit, "DEST", tmp_path)
    with pytest.raises(ValueError, match="Colonnes des paires"):
        audit.audit_tables(pairs)


def test_published_aggregates_match_reconstructed_pairs():
    pairs = pd.read_csv(audit.DEST / "diagnostics/finances_appariees.csv")
    audit.audit_tables(pairs)

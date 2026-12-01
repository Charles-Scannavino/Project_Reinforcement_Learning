from pathlib import Path

import pandas as pd
import pytest

from src import run_combined_batch as batch


def windows_denial(code):
    error = PermissionError("CSV replacement denied")
    error.winerror = code
    return error


@pytest.mark.parametrize("winerror", [5, 32, 33])
def test_atomic_csv_recovers_from_windows_lock(tmp_path, monkeypatch, winerror):
    target = tmp_path / "progress.csv"
    target.write_bytes(b"old\n")
    temporary = target.with_suffix(".tmp")
    replace = Path.replace
    delays = []

    def locked_then_released(source, dest):
        assert dest.read_bytes() == b"old\n"
        assert source == temporary
        assert source.read_text().splitlines() == ["completed", "179"]
        if len(delays) < 2:
            raise windows_denial(winerror)
        return replace(source, dest)

    monkeypatch.setattr(Path, "replace", locked_then_released)
    monkeypatch.setattr(batch, "sleep", delays.append)
    batch.atomic_csv(pd.DataFrame({"completed": [179]}), target)
    assert delays == [0.1, 0.2]
    assert target.read_text().splitlines() == ["completed", "179"]
    assert not temporary.exists()


@pytest.mark.parametrize(("winerror", "retries"), [(5, 7), (87, 0)])
def test_atomic_csv_preserves_both_files_on_failure(
    tmp_path, monkeypatch, winerror, retries
):
    target = tmp_path / "progress.csv"
    target.write_bytes(b"previous\n")
    failure = windows_denial(winerror)
    delays = []

    def denied(source, dest):
        raise failure

    monkeypatch.setattr(Path, "replace", denied)
    monkeypatch.setattr(batch, "sleep", delays.append)
    with pytest.raises(PermissionError, match="CSV replacement denied") as exc:
        batch.atomic_csv(pd.DataFrame({"completed": [179]}), target)
    assert exc.value is failure
    assert len(delays) == retries
    assert target.read_bytes() == b"previous\n"
    assert target.with_suffix(".tmp").read_text().splitlines() == ["completed", "179"]

"""Atomic filesystem utilities, SHA-256 verification, and runtime guards."""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import tempfile
from collections.abc import Iterable, Iterator, Mapping
from contextlib import contextmanager
from pathlib import Path
from typing import Any

_HASH_CHUNK_BYTES = 65_536


def require(
    condition: bool,
    message: str,
    exc_type: type[Exception] = ValueError,
) -> None:
    """Enforce a runtime invariant unconditionally (unlike ``assert``).

    Args:
        condition: Boolean invariant that must evaluate to ``True``.
        message: Diagnostic error message raised when ``condition`` is falsy.
        exc_type: Exception class to raise on violation.

    Raises:
        exc_type: Always raised when ``condition`` is falsy.
    """
    if not condition:
        raise exc_type(message)


def sha256_file(path: Path | str) -> str:
    """Compute the lowercase hexadecimal SHA-256 digest of a file.

    Args:
        path: Path to the file to hash.

    Returns:
        64-character lowercase SHA-256 hex digest.

    Raises:
        FileNotFoundError: If ``path`` does not point to an existing file.
    """
    file_path = Path(path)
    if not file_path.is_file():
        raise FileNotFoundError(file_path)

    digest = hashlib.sha256()
    with file_path.open("rb") as handle:
        while chunk := handle.read(_HASH_CHUNK_BYTES):
            digest.update(chunk)
    return digest.hexdigest()


def read_json(path: Path | str) -> Any:
    """Read and deserialize a UTF-8 JSON file.

    Args:
        path: Path to the JSON file.

    Returns:
        Decoded Python object.
    """
    return json.loads(Path(path).read_text(encoding="utf-8"))


def write_json(path: Path | str, data: Any, *, indent: int = 2) -> None:
    """Atomically write formatted UTF-8 JSON to disk via sibling temp replacement.

    Args:
        path: Destination file path (parent directories are created if absent).
        data: JSON-serializable payload.
        indent: Number of indentation spaces for pretty-printing.
    """
    dest = Path(path)
    dest.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(data, indent=indent)

    fd, tmp_name = tempfile.mkstemp(
        prefix=f".{dest.name}.tmp-",
        dir=dest.parent,
    )
    tmp_path = Path(tmp_name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(payload)
        os.replace(tmp_path, dest)
    except BaseException:
        tmp_path.unlink(missing_ok=True)
        raise


@contextmanager
def atomic_output_dir(target: Path | str, *, overwrite: bool = False) -> Iterator[Path]:
    """Stage outputs in a sibling temporary directory and promote atomically on exit.

    If an exception is raised inside the context block, the staging directory is
    deleted and ``target`` remains untouched. When ``overwrite=True`` and ``target``
    already exists, the previous directory is backed up and restored if promotion
    fails.

    Args:
        target: Final destination directory path.
        overwrite: Whether replacing an existing ``target`` directory is permitted.

    Yields:
        Path to the temporary staging directory where callers should write files.

    Raises:
        FileExistsError: If ``target`` already exists and ``overwrite`` is ``False``.
    """
    dest = Path(target)
    if dest.exists() and not overwrite:
        raise FileExistsError(f"Output directory already exists: {dest}")

    dest.parent.mkdir(parents=True, exist_ok=True)
    staging = Path(tempfile.mkdtemp(prefix=f".{dest.name}.tmp-", dir=dest.parent))
    backup: Path | None = None

    try:
        yield staging
        if dest.exists():
            backup_dir = Path(
                tempfile.mkdtemp(prefix=f".{dest.name}.bak-", dir=dest.parent)
            )
            backup_dir.rmdir()
            backup = backup_dir
            dest.rename(backup)
        staging.rename(dest)
    except BaseException:
        shutil.rmtree(staging, ignore_errors=True)
        if backup is not None and backup.exists() and not dest.exists():
            backup.rename(dest)
        raise
    else:
        if backup is not None:
            shutil.rmtree(backup, ignore_errors=True)


def verify_protected_files(
    paths: Iterable[Path | str] | Mapping[Path | str, str],
    expected_hashes: Mapping[Path | str, str] | None = None,
) -> dict[Path, str]:
    """Compute and optionally verify SHA-256 digests for protected artifact files.

    Args:
        paths: Either an iterable of file paths to hash, or a ``{path: sha256}``
            mapping of expected hashes to verify.
        expected_hashes: Optional mapping of expected SHA-256 hex digests when
            ``paths`` is passed as an iterable.

    Returns:
        Dictionary mapping each resolved ``Path`` to its verified SHA-256 digest.

    Raises:
        FileNotFoundError: If any protected file is missing.
        RuntimeError: If any file's digest does not match its expected SHA-256.
    """
    expected: dict[Path, str] | None
    file_paths: list[Path]

    if isinstance(paths, Mapping):
        expected = {Path(k): v for k, v in paths.items()}
        file_paths = list(expected.keys())
    else:
        file_paths = [Path(p) for p in paths]
        expected = (
            {Path(k): v for k, v in expected_hashes.items()}
            if expected_hashes is not None
            else None
        )

    actual: dict[Path, str] = {}
    for file_path in file_paths:
        digest = sha256_file(file_path)
        if expected is not None and file_path in expected:
            want = expected[file_path]
            if digest != want:
                raise RuntimeError(
                    f"Protected file modified: {file_path} "
                    f"(expected {want}, got {digest})"
                )
        actual[file_path] = digest

    return actual

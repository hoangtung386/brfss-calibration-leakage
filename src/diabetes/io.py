"""Artifact helpers: hashing, JSON, YAML and tabular files."""

from __future__ import annotations

import hashlib
import json
import platform
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pandas as pd
import yaml


def sha256_file(path: str | Path, chunk_size: int = 1 << 20) -> str:
    """Return the SHA-256 hex digest of a file."""
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(chunk_size), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_yaml(path: str | Path) -> dict[str, Any]:
    """Read a YAML file into a dictionary."""
    with open(path, encoding="utf-8") as handle:
        return yaml.safe_load(handle) or {}


def code_hash(root: str | Path) -> str:
    """SHA-256 over the package source and the model configs.

    Covers every file whose content can change a chosen configuration, so a
    frozen selection record can be tied to the tree that produced it.
    """
    root = Path(root)
    digest = hashlib.sha256()
    files = sorted((root / "src" / "diabetes").rglob("*.py"))
    files += sorted((root / "configs" / "models").glob("*.yaml"))
    for path in files:
        digest.update(path.relative_to(root).as_posix().encode())
        digest.update(path.read_bytes())
    return digest.hexdigest()


def config_hash(config: dict[str, Any], seed: int) -> str:
    """Return a short run_id hashed from a config and a seed."""
    payload = json.dumps(
        {"config": config, "seed": seed}, sort_keys=True, default=str
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:12]


def write_json(obj: Any, path: str | Path) -> Path:
    """Write JSON, creating parent directories."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(obj, handle, indent=2, default=str)
    return path


def read_json(path: str | Path) -> Any:
    """Read a JSON file."""
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)


def write_table(df: pd.DataFrame, path: str | Path) -> Path:
    """Write a DataFrame as parquet or csv, chosen by suffix."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.suffix == ".parquet":
        df.to_parquet(path, index=False)
    else:
        df.to_csv(path, index=False)
    return path


def read_table(path: str | Path) -> pd.DataFrame:
    """Read a parquet or csv file."""
    path = Path(path)
    if path.suffix == ".parquet":
        return pd.read_parquet(path)
    return pd.read_csv(path)


def read_results(directory: str | Path, pattern: str) -> pd.DataFrame:
    """Concatenate every table in ``directory`` that matches ``pattern``."""
    files = sorted(Path(directory).glob(pattern))
    if not files:
        raise FileNotFoundError(f"No {pattern} files in {directory}")
    return pd.concat([read_table(f) for f in files], ignore_index=True)


def build_manifest(dataset_path: str | Path) -> dict[str, Any]:
    """Describe the environment and the dataset hash for one run."""
    return {
        "dataset_sha256": sha256_file(dataset_path),
        "python": sys.version,
        "platform": platform.platform(),
        "created_at": datetime.now(UTC).isoformat(),
    }

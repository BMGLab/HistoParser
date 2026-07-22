"""Configuration loading and validation for HistoParser.

Configs are YAML files (see ``configs/``). We keep the surface small and explicit:
a config is a nested mapping with a small set of well-known top-level keys. Paths
are resolved relative to the repository root unless absolute.
"""
from __future__ import annotations

import dataclasses
import hashlib
import json
from pathlib import Path
from typing import Any

import yaml


def repo_root() -> Path:
    """Return the repository root (two levels up from this file's package)."""
    return Path(__file__).resolve().parents[2]


@dataclasses.dataclass(frozen=True)
class Config:
    """Immutable view over a loaded configuration mapping.

    Attributes
    ----------
    mode:
        ``legacy_reproduction`` | ``hardened_primary`` | ``smoke`` | benchmark name.
    data:
        Mapping of logical data keys to paths (resolved).
    params:
        Scientific parameters (seeds, thresholds, k ranges, ...).
    raw:
        The full raw mapping as loaded from YAML.
    source_path:
        Path the config was loaded from (or ``None`` for in-memory configs).
    """

    mode: str
    data: dict[str, Any]
    params: dict[str, Any]
    raw: dict[str, Any]
    source_path: Path | None = None

    def get(self, dotted_key: str, default: Any = None) -> Any:
        """Fetch a value by dotted path, e.g. ``params.seeds.numpy``."""
        node: Any = self.raw
        for part in dotted_key.split("."):
            if isinstance(node, dict) and part in node:
                node = node[part]
            else:
                return default
        return node

    def resolve_path(self, key: str, default: str | None = None) -> Path:
        """Resolve a ``data`` path key to an absolute :class:`Path`."""
        val = self.data.get(key, default)
        if val is None:
            raise KeyError(f"Config data key '{key}' is not set (config: {self.source_path}).")
        p = Path(val)
        return p if p.is_absolute() else (repo_root() / p)

    def config_hash(self) -> str:
        """Deterministic short hash of the config content (for run IDs)."""
        blob = json.dumps(self.raw, sort_keys=True, default=str).encode()
        return hashlib.sha256(blob).hexdigest()[:12]


def load_config(path: str | Path) -> Config:
    """Load and lightly validate a YAML config file."""
    path = Path(path)
    if not path.is_absolute():
        path = repo_root() / path
    if not path.exists():
        raise FileNotFoundError(f"Config not found: {path}")
    with path.open("r", encoding="utf-8") as fh:
        raw = yaml.safe_load(fh) or {}
    if not isinstance(raw, dict):
        raise ValueError(f"Config {path} did not parse to a mapping.")
    mode = raw.get("mode", path.stem)
    data = dict(raw.get("data", {}))
    params = dict(raw.get("params", {}))
    return Config(mode=mode, data=data, params=params, raw=raw, source_path=path)


def config_from_dict(raw: dict[str, Any]) -> Config:
    """Build a :class:`Config` from an in-memory mapping (used in tests)."""
    return Config(
        mode=raw.get("mode", "adhoc"),
        data=dict(raw.get("data", {})),
        params=dict(raw.get("params", {})),
        raw=raw,
        source_path=None,
    )

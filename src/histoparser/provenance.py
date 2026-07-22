"""Provenance capture: git SHA, config hash, environment, seeds, timings.

Every analysis writes a provenance record next to its outputs so that any figure
or table can be traced to the exact code + config + environment that produced it.
"""
from __future__ import annotations

import contextlib
import dataclasses
import hashlib
import json
import os
import platform
import random
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

from .config import repo_root


def _safe(cmd: list[str]) -> str | None:
    try:
        return subprocess.check_output(cmd, cwd=repo_root(), stderr=subprocess.DEVNULL).decode().strip()
    except Exception:
        return None


def git_sha() -> str | None:
    return _safe(["git", "rev-parse", "HEAD"])


def git_dirty() -> bool | None:
    status = _safe(["git", "status", "--porcelain"])
    return None if status is None else bool(status.strip())


def package_versions() -> dict[str, str]:
    versions: dict[str, str] = {"python": sys.version.split()[0]}
    for mod in ["numpy", "pandas", "scipy", "sklearn", "matplotlib", "statsmodels", "yaml"]:
        try:
            m = __import__(mod)
            versions[mod] = getattr(m, "__version__", "unknown")
        except Exception:
            versions[mod] = "not-installed"
    return versions


def hardware_info() -> dict[str, Any]:
    info: dict[str, Any] = {
        "platform": platform.platform(),
        "processor": platform.processor() or platform.machine(),
        "cpu_count": os.cpu_count(),
    }
    # RAM (best effort, no hard dependency on psutil)
    try:
        import resource  # unix only

        info["max_rss_kb_self"] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    except Exception:
        pass
    try:
        pages = os.sysconf("SC_PHYS_PAGES")
        page_size = os.sysconf("SC_PAGE_SIZE")
        info["total_ram_gb"] = round(pages * page_size / 1e9, 2)
    except Exception:
        pass
    info["gpu"] = _detect_gpu()
    return info


def _detect_gpu() -> str:
    out = _safe(["nvidia-smi", "--query-gpu=name", "--format=csv,noheader"])
    return out if out else "none-detected"


def sha256_file(path: str | Path, max_bytes: int = 1 << 22) -> str:
    """sha256 over up to ``max_bytes`` of a file (fingerprint for large inputs)."""
    h = hashlib.sha256()
    p = Path(path)
    with p.open("rb") as fh:
        h.update(fh.read(max_bytes))
    return h.hexdigest()


def set_all_seeds(seed: int) -> None:
    """Seed Python and NumPy (and torch/umap if importable) deterministically."""
    random.seed(seed)
    try:
        import numpy as np

        np.random.seed(seed)
    except Exception:
        pass
    os.environ["PYTHONHASHSEED"] = str(seed)
    with contextlib.suppress(Exception):
        import torch

        torch.manual_seed(seed)
        if torch.cuda.is_available():
            torch.cuda.manual_seed_all(seed)


@dataclasses.dataclass
class Provenance:
    """Accumulates provenance for a single run and serialises to JSON."""

    run_id: str
    mode: str
    config_hash: str
    command: str
    git_sha: str | None
    git_dirty: bool | None
    packages: dict[str, str]
    hardware: dict[str, Any]
    seeds: dict[str, int]
    inputs: dict[str, str] = dataclasses.field(default_factory=dict)
    start_time: float = dataclasses.field(default_factory=time.time)
    end_time: float | None = None
    extra: dict[str, Any] = dataclasses.field(default_factory=dict)

    def add_input(self, key: str, path: str | Path) -> None:
        p = Path(path)
        if p.exists() and p.is_file():
            self.inputs[key] = sha256_file(p)[:16]
        else:
            self.inputs[key] = "missing"

    def finalize(self) -> Provenance:
        self.end_time = time.time()
        return self

    def to_dict(self) -> dict[str, Any]:
        d = dataclasses.asdict(self)
        if self.end_time is not None:
            d["duration_sec"] = round(self.end_time - self.start_time, 3)
        return d

    def write(self, path: str | Path) -> Path:
        p = Path(path)
        p.parent.mkdir(parents=True, exist_ok=True)
        with p.open("w", encoding="utf-8") as fh:
            json.dump(self.to_dict(), fh, indent=2, default=str)
        return p


def new_provenance(mode: str, config_hash: str, seeds: dict[str, int],
                   command: str | None = None) -> Provenance:
    """Construct a provenance record with the environment captured."""
    cmd = command if command is not None else " ".join(sys.argv)
    run_id = f"{mode}-{config_hash}-{int(time.time())}"
    return Provenance(
        run_id=run_id,
        mode=mode,
        config_hash=config_hash,
        command=cmd,
        git_sha=git_sha(),
        git_dirty=git_dirty(),
        packages=package_versions(),
        hardware=hardware_info(),
        seeds=dict(seeds),
    )

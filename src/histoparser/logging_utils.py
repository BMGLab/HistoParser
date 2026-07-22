"""Structured logging helpers.

A single ``get_logger`` returns a module logger configured for human-readable
console output; runs additionally tee a JSONL log via :func:`add_run_logfile`.
"""
from __future__ import annotations

import json
import logging
from pathlib import Path

_CONFIGURED = False


class _JsonlHandler(logging.Handler):
    """Write each record as one JSON line."""

    def __init__(self, path: Path) -> None:
        super().__init__()
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._fh = self.path.open("a", encoding="utf-8")

    def emit(self, record: logging.LogRecord) -> None:  # noqa: D401
        payload = {
            "level": record.levelname,
            "name": record.name,
            "msg": record.getMessage(),
        }
        self._fh.write(json.dumps(payload) + "\n")
        self._fh.flush()


def get_logger(name: str = "histoparser") -> logging.Logger:
    """Return a configured logger (idempotent)."""
    global _CONFIGURED
    logger = logging.getLogger(name)
    if not _CONFIGURED:
        handler = logging.StreamHandler()
        handler.setFormatter(logging.Formatter("%(asctime)s [%(levelname)s] %(name)s: %(message)s"))
        root = logging.getLogger("histoparser")
        root.addHandler(handler)
        root.setLevel(logging.INFO)
        _CONFIGURED = True
    return logger


def add_run_logfile(path: str | Path, name: str = "histoparser") -> _JsonlHandler:
    """Attach a JSONL logfile handler and return it (caller may remove it later)."""
    handler = _JsonlHandler(Path(path))
    logging.getLogger(name).addHandler(handler)
    return handler

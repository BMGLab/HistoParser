"""Schema validation with actionable errors.

These validators fail loudly (with the *reason* and *what to do*) when a required
column, identifier, physical-resolution field, or file is missing, per the data
governance requirements. They are intentionally dependency-light (pandas only).
"""
from __future__ import annotations

from collections.abc import Iterable
from pathlib import Path

import pandas as pd


class DataValidationError(ValueError):
    """Raised when input data does not meet a required schema."""


def require_columns(df: pd.DataFrame, columns: Iterable[str], *, context: str) -> None:
    """Assert that ``df`` contains all ``columns``; else raise with the diff."""
    missing = [c for c in columns if c not in df.columns]
    if missing:
        raise DataValidationError(
            f"[{context}] missing required column(s): {missing}. "
            f"Present columns (first 20): {list(df.columns)[:20]}. "
            f"Action: check the input file's header or update the config column mapping."
        )


def require_file(path: str | Path, *, context: str, hint: str = "") -> Path:
    """Assert a file exists; else raise a message that says where to put it."""
    p = Path(path)
    if not p.exists():
        raise DataValidationError(
            f"[{context}] required file not found: {p}. "
            + (f"Action: {hint}" if hint else "Action: provide the file or set its path in the config.")
        )
    return p


def require_nonempty(df: pd.DataFrame, *, context: str) -> None:
    if df is None or len(df) == 0:
        raise DataValidationError(f"[{context}] table is empty after loading/filtering.")


def require_unique(df: pd.DataFrame, column: str, *, context: str) -> None:
    if df[column].duplicated().any():
        dups = df[column][df[column].duplicated()].unique().tolist()
        raise DataValidationError(
            f"[{context}] column '{column}' must be unique but has duplicates: {dups[:10]}."
        )


def warn_missing_physical_resolution(mpp: float | None, *, context: str) -> list[str]:
    """Return a list of warnings (not exceptions) about absent MPP metadata."""
    warnings: list[str] = []
    if mpp is None:
        warnings.append(
            f"[{context}] microns-per-pixel (MPP) is unavailable; patch scale cannot be "
            "harmonized. Provide WSIs or an MPP override table (data/manifests/mpp_overrides.tsv)."
        )
    return warnings


# Canonical schema fragments used across the codebase.
HISTO_FEATURE_ID_COL = "ImageID"
CLUSTER_COL = "Cluster"
RADIOMICS_ID_COL = "SubjectID"

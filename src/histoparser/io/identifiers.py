"""Patient-identifier resolution.

Issue 13 of the audit: ``cluster_genetic.csv`` carries three cross-cutting patient
identifiers (``PatientID``, ``case_id``, and the prefix of ``preferred_sample_name``)
that disagree in 59/69 rows and give different patient counts (34 vs 25). Because
every patient-aware fold and association depends on which key is trusted, this
module makes the choice explicit and offers a *leakage-safe* conservative grouping
that never splits observations sharing any identifier.

The functions here are pure and unit-tested.
"""
from __future__ import annotations

import re

import pandas as pd

_NAME_PREFIX = re.compile(r"^(C\d+)")
_NAME_SUFFIX = re.compile(r"-([A-Za-z0-9]+)$")

# Turkish spreadsheet booleans found in the genomic columns (issue 14).
TRUE_TOKENS = {"DOĞRU", "DOGRU", "TRUE", "True", "1", "Yes", "YES"}
FALSE_TOKENS = {"YANLIŞ", "YANLIS", "FALSE", "False", "0", "No", "NO"}


def sample_name_prefix(series: pd.Series) -> pd.Series:
    """Extract the ``C#######`` case prefix from ``preferred_sample_name``."""
    return series.astype("string").str.extract(_NAME_PREFIX, expand=False)


def recurrence_suffix(series: pd.Series) -> pd.Series:
    """Extract the recurrence/primary suffix (TP/TR1/...) from a sample name."""
    return series.astype("string").str.extract(_NAME_SUFFIX, expand=False)


def normalize_boolean(series: pd.Series) -> pd.Series:
    """Map locale-specific/boolean-like tokens to nullable boolean.

    Unrecognized non-null tokens are preserved as ``pd.NA`` so callers can decide,
    but the common GBM booleans (DOĞRU/YANLIŞ, Del/Amp handled elsewhere) map cleanly.
    """
    def _map(v: object) -> object:
        if pd.isna(v):
            return pd.NA
        s = str(v).strip()
        if s in TRUE_TOKENS:
            return True
        if s in FALSE_TOKENS:
            return False
        return pd.NA

    return series.map(_map).astype("boolean")


def conservative_group(
    df: pd.DataFrame,
    id_columns: list[str],
    *,
    out_col: str = "conservative_group",
) -> pd.Series:
    """Assign a leakage-safe group id via connected components over shared identifiers.

    Two rows are placed in the same group if they share a non-null value in *any*
    of ``id_columns``. This guarantees that observations linked by any identifier
    are never separated across CV folds, which is the conservative (anti-leakage)
    choice when identifiers disagree.

    Returns a Series of stable integer-ish group labels (strings ``g0``, ``g1``, ...)
    aligned to ``df.index``.
    """
    n = len(df)
    parent = list(range(n))

    def find(x: int) -> int:
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a: int, b: int) -> None:
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[max(ra, rb)] = min(ra, rb)

    pos = {i: idx for i, idx in enumerate(df.index)}
    inv = {idx: i for i, idx in pos.items()}
    for col in id_columns:
        if col not in df.columns:
            continue
        groups: dict[object, list[int]] = {}
        for idx, val in df[col].items():
            if pd.isna(val):
                continue
            groups.setdefault(val, []).append(inv[idx])
        for members in groups.values():
            first = members[0]
            for m in members[1:]:
                union(first, m)

    roots = [find(i) for i in range(n)]
    # Relabel roots to compact ``g<int>`` in order of first appearance.
    relabel: dict[int, str] = {}
    labels = []
    for r in roots:
        if r not in relabel:
            relabel[r] = f"g{len(relabel)}"
        labels.append(relabel[r])
    return pd.Series(labels, index=df.index, name=out_col)


def resolve_patient_key(df: pd.DataFrame, key: str) -> pd.Series:
    """Return the patient-group series for a named grouping strategy.

    Supported ``key`` values:
      * ``PatientID_legacy`` - the (corrupted) legacy ``PatientID`` column.
      * ``case_id``          - the ``case_id`` column.
      * ``name_prefix``      - prefix of ``preferred_sample_name``.
      * ``conservative_group`` - connected components over all three (default hardened).
      * ``SubjectID``        - radiomics MRI subject id (pass-through if present).
    """
    if key == "PatientID_legacy":
        return df["PatientID"].astype("string")
    if key == "case_id":
        return df["case_id"].astype("string")
    if key == "name_prefix":
        return sample_name_prefix(df["preferred_sample_name"])
    if key == "SubjectID":
        return df["SubjectID"].astype("string")
    if key == "conservative_group":
        work = df.copy()
        if "name_prefix" not in work.columns and "preferred_sample_name" in work.columns:
            work["name_prefix"] = sample_name_prefix(work["preferred_sample_name"])
        cols = [c for c in ["case_id", "PatientID", "name_prefix"] if c in work.columns]
        return conservative_group(work, cols)
    raise ValueError(f"Unknown patient grouping key: {key!r}")


def grouping_summary(df: pd.DataFrame) -> dict[str, int]:
    """Report the number of distinct patients under each grouping strategy."""
    out: dict[str, int] = {}
    for key in ["PatientID_legacy", "case_id", "name_prefix", "conservative_group"]:
        try:
            out[key] = int(resolve_patient_key(df, key).nunique())
        except Exception:
            out[key] = -1
    return out

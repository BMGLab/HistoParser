"""Aggregate every comparator adapter into a single honest status table.

This module calls each adapter's detection/``run`` and collects the resulting
records: the legacy tissue rule genuinely runs (``status == "available"``) while
every uninstalled comparator returns a structured failure record
(``status == "unavailable"``). The result is a machine-readable manifest of
exactly which component-level comparisons could and could not execute in this
environment -- no comparison is silently skipped, and no metric is fabricated.
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd

from . import (
    cellprofiler,
    deep_embeddings,
    histoqc,
    hovernet,
    legacy_histoparser,
    pyradiomics,
    qupath,
    stardist,
    tiatoolbox,
)

# Column order for the emitted table.
_COLUMNS = ["comparator", "status", "version", "component_role", "reason", "install_hint"]


def comparator_status() -> list[dict]:
    """Run every adapter's detection and return the list of status records.

    Returns:
        A list of record dicts, one per comparator, each carrying the keys in
        :data:`_COLUMNS`. The legacy adapter reports ``available``; the rest
        report ``unavailable`` with a reason and install hint.
    """
    return [
        legacy_histoparser.run(),
        histoqc.run(),
        tiatoolbox.run(),
        stardist.run(),
        hovernet.run(),
        cellprofiler.run(),
        qupath.run(),
        pyradiomics.run(),
        deep_embeddings.run(),
    ]


def write_comparator_table(
    out_path: str = "reports/tables/comparator_status.tsv",
) -> None:
    """Write the comparator status records to a TSV file.

    Args:
        out_path: Destination TSV path. Parent directories are created if needed.

    Returns:
        None. Writes a tab-separated table with columns
        ``comparator, status, version, component_role, reason, install_hint``.
    """
    records = comparator_status()
    frame = pd.DataFrame(records, columns=_COLUMNS)
    destination = Path(out_path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(destination, sep="\t", index=False)

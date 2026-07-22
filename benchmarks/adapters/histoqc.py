"""HistoQC comparator adapter (tissue mask + quality control).

HistoQC (https://github.com/choosehappy/HistoQC) is an open-source quality
control pipeline for whole-slide images. It produces tissue masks and a battery
of QC flags (pen markings, blur, coverslip edges, bubbles, fold artifacts,
stain issues) driven by a per-cohort ``.ini`` configuration.

In this environment HistoQC is not installed, and even if it were it needs the
original WSIs plus a config to run -- neither is present. This adapter therefore
detects the tool and returns a structured failure record instead of raising.
"""
from __future__ import annotations

from . import failure_record, try_import


def component_role() -> str:
    """Return the pipeline stage this comparator competes at."""
    return "tissue mask + QC"


def run(thumbnails_dir: str | None = None) -> dict:
    """Detect HistoQC and return a failure record when it cannot run.

    Args:
        thumbnails_dir: Optional directory of slide thumbnails/WSIs HistoQC would
            process. Unused when HistoQC is unavailable; kept so the call site is
            stable once inputs and the tool are provided.

    Returns:
        A failure record (``status == "unavailable"``) whether the import fails
        or the tool imports but its WSI inputs / config are absent. Never a
        fabricated metric.
    """
    module, error = try_import("histoqc")
    if module is None:
        reason = f"HistoQC not importable ({error})"
    else:
        reason = (
            "HistoQC importable but requires the original WSIs and a HistoQC "
            "config (.ini); neither is present in this checkout"
        )
    return failure_record(
        comparator="HistoQC",
        reason=reason,
        install_hint="pip install histoqc (needs its config + WSIs)",
        component_role=component_role(),
    )

"""Comparator adapters for the HistoParser component-level benchmarks.

Many tools HistoParser is compared against (HistomicsTK, StarDist, HoVer-Net,
HistoQC, QuPath, CellProfiler, TIAToolbox, PyRadiomics, ResNet50/deep
embeddings) are **not installed** in this environment, and the whole-slide
images / raw MRI volumes / expert annotations they need are **absent**.

Rather than crash or silently skip, every adapter in this package is a real,
importable module that:

1. documents what the comparator does and its component role/scope,
2. attempts to import/detect the tool (and, where relevant, its inputs), and
3. if it cannot actually run, returns a structured *failure record* instead of
   raising -- an explicit, honest statement that the comparison did not execute.

The one exception is :mod:`benchmarks.adapters.legacy_histoparser`, which
reproduces the legacy tissue rule with numpy only and therefore genuinely runs.

No adapter ever fabricates a metric. A comparator that cannot run leaves a
failure record; a comparator that can run reports what it actually computed.

The canonical failure-record schema is::

    {
        "comparator":     <str>,          # human-readable tool name
        "status":         "unavailable",  # always, for a failure record
        "reason":         <str>,          # why it could not run
        "version":        None,           # unknown because it did not import
        "install_hint":   <str>,          # how to enable it
        "component_role": <str>,          # which pipeline stage it competes at
    }
"""
from __future__ import annotations

import importlib
from types import ModuleType


def failure_record(
    comparator: str,
    reason: str,
    install_hint: str,
    component_role: str,
    version: str | None = None,
) -> dict:
    """Build the structured failure record returned when a comparator cannot run.

    Args:
        comparator: Human-readable name of the comparator tool (e.g. ``"StarDist"``).
        reason: Concise explanation of why the comparator could not execute
            (an import error string, or a note that required inputs are absent).
        install_hint: Actionable hint describing how to enable the comparator.
        component_role: Which pipeline stage the comparator competes at
            (e.g. ``"nuclear segmentation (deep)"``).
        version: Detected version if any; ``None`` when the tool did not import.

    Returns:
        A dict with the canonical failure-record schema and
        ``status == "unavailable"``. Never contains a fabricated metric.
    """
    return {
        "comparator": comparator,
        "status": "unavailable",
        "reason": reason,
        "version": version,
        "install_hint": install_hint,
        "component_role": component_role,
    }


def try_import(module_name: str) -> tuple[ModuleType | None, str | None]:
    """Attempt to import a module without raising.

    Args:
        module_name: Importable module name (e.g. ``"stardist"``).

    Returns:
        A ``(module, None)`` tuple on success, or ``(None, error_str)`` on
        failure, where ``error_str`` is a short ``"<Exc>: <msg>"`` description of
        why the import failed.
    """
    try:
        module = importlib.import_module(module_name)
        return module, None
    except Exception as exc:  # noqa: BLE001 - any import failure is a "not available"
        return None, f"{type(exc).__name__}: {exc}"


__all__ = ["failure_record", "try_import"]

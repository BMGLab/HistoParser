"""CellProfiler comparator adapter (handcrafted feature extraction).

CellProfiler (https://cellprofiler.org) extracts handcrafted morphological,
intensity, and texture features from object masks. It competes with the
HistoParser/HistomicsTK handcrafted-feature stage: given nuclei objects, it can
measure an alternative feature set to cross-check HistoParser's descriptors.

CellProfiler is not installed here. In batch use it is driven headlessly by a
fixed pipeline file (``.cppipe``/``.cpproj``) over exported object images -- none
of which are present. This adapter detects the tool and returns a structured
failure record instead of raising.
"""
from __future__ import annotations

from . import failure_record, try_import


def component_role() -> str:
    """Return the pipeline stage this comparator competes at."""
    return "handcrafted feature extraction"


def run(pipeline_file: str | None = None) -> dict:
    """Detect CellProfiler and return a failure record when it cannot run.

    Args:
        pipeline_file: Optional path to a headless CellProfiler pipeline
            (``.cppipe``) that would define the measured features. Unused when
            CellProfiler is unavailable.

    Returns:
        A failure record (``status == "unavailable"``). Never a fabricated metric.
    """
    module, error = try_import("cellprofiler")
    if module is None:
        reason = f"cellprofiler not importable ({error})"
    else:
        reason = (
            "cellprofiler importable but requires a headless pipeline file "
            "(.cppipe) and exported object images; neither is present"
        )
    return failure_record(
        comparator="CellProfiler",
        reason=reason,
        install_hint=(
            "pip install cellprofiler; run headless with "
            "`cellprofiler -c -r -p <pipeline.cppipe> -o <out> -i <images>` "
            "using a fixed pipeline file"
        ),
        component_role=component_role(),
    )

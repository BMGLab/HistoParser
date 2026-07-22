"""TIAToolbox comparator adapter (tissue masking + nuclear segmentation).

TIAToolbox (https://github.com/TissueImageAnalytics/tiatoolbox) is a
computational-pathology toolkit. It competes with HistoParser at two component
stages: WSI **tissue masking** (Otsu/morphological tissue detectors) and
**nuclear segmentation** (e.g. its HoVer-Net / NuClick model wrappers).

It is not installed here, and its models additionally require the WSIs (and,
for the deep segmenters, pretrained weights + a GPU). This adapter detects the
tool and returns a structured failure record instead of raising.
"""
from __future__ import annotations

from . import failure_record, try_import


def component_role() -> str:
    """Return the pipeline stage(s) this comparator competes at."""
    return "tissue masking + nuclear segmentation"


def run(wsi_dir: str | None = None) -> dict:
    """Detect TIAToolbox and return a failure record when it cannot run.

    Args:
        wsi_dir: Optional directory of whole-slide images TIAToolbox would read.
            Unused when the tool is unavailable.

    Returns:
        A failure record (``status == "unavailable"``). Never a fabricated metric.
    """
    module, error = try_import("tiatoolbox")
    if module is None:
        reason = f"tiatoolbox not importable ({error})"
    else:
        reason = (
            "tiatoolbox importable but requires the WSIs (and pretrained weights "
            "+ GPU for its deep nuclear segmenters); none present in this checkout"
        )
    return failure_record(
        comparator="TIAToolbox",
        reason=reason,
        install_hint="pip install tiatoolbox",
        component_role=component_role(),
    )

"""StarDist comparator adapter (deep nuclear segmentation).

StarDist (https://github.com/stardist/stardist) is a deep-learning nucleus
detector that predicts star-convex polygons. It competes with the
HistoParser/HistomicsTK Kofahi nuclear-segmentation stage as an alternative
instance segmenter for evaluating segmentation quality (PQ/DQ/SQ/AJI/Dice/F1).

StarDist (and its TensorFlow backend) is not installed here, and it also needs
the WSIs/patches plus a pretrained 2D model. This adapter detects the tool and
returns a structured failure record instead of raising.
"""
from __future__ import annotations

from . import failure_record, try_import


def component_role() -> str:
    """Return the pipeline stage this comparator competes at."""
    return "nuclear segmentation (deep)"


def run(patches_dir: str | None = None) -> dict:
    """Detect StarDist and return a failure record when it cannot run.

    Args:
        patches_dir: Optional directory of RGB patches to segment. Unused when
            StarDist is unavailable.

    Returns:
        A failure record (``status == "unavailable"``). Never a fabricated metric.
    """
    module, error = try_import("stardist")
    if module is None:
        reason = f"stardist not importable ({error})"
    else:
        reason = (
            "stardist importable but requires a pretrained 2D model plus the "
            "patches/WSIs to segment; neither is present in this checkout"
        )
    return failure_record(
        comparator="StarDist",
        reason=reason,
        install_hint="pip install stardist tensorflow",
        component_role=component_role(),
    )

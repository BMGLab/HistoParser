"""HoVer-Net comparator adapter (deep nuclear segmentation).

HoVer-Net (https://github.com/vqdang/hover_net) is a deep network for
simultaneous nuclear instance segmentation and classification. It competes with
the HistoParser/HistomicsTK Kofahi nuclear-segmentation stage as an alternative
instance segmenter for evaluating segmentation quality (PQ/DQ/SQ/AJI/Dice/F1).

HoVer-Net is **not a pip package**: it ships as a cloned repository and needs
downloaded pretrained weights and a GPU (PyTorch), plus the WSIs/patches to run.
None of that is present here. This adapter attempts a best-effort import and
returns a structured failure record instead of raising.
"""
from __future__ import annotations

from . import failure_record, try_import


def component_role() -> str:
    """Return the pipeline stage this comparator competes at."""
    return "nuclear segmentation (deep, HoVer-Net)"


def run(patches_dir: str | None = None, weights_path: str | None = None) -> dict:
    """Detect HoVer-Net and return a failure record when it cannot run.

    Args:
        patches_dir: Optional directory of RGB patches to segment.
        weights_path: Optional path to pretrained HoVer-Net weights.

    Returns:
        A failure record (``status == "unavailable"``). HoVer-Net is not on
        PyPI, so a missing/unimportable ``hover_net`` module is expected; the
        record documents the repo + weights + GPU requirement. Never a
        fabricated metric.
    """
    module, error = try_import("hover_net")
    if module is None:
        reason = (
            "hover_net not importable (not a pip package). It requires a cloned "
            f"repo, downloaded pretrained weights, and a GPU (PyTorch) [{error}]"
        )
    else:
        reason = (
            "hover_net importable but requires downloaded pretrained weights, a "
            "GPU, and the patches/WSIs to segment; none present in this checkout"
        )
    return failure_record(
        comparator="HoVer-Net",
        reason=reason,
        install_hint=(
            "git clone https://github.com/vqdang/hover_net; download pretrained "
            "weights; run on a GPU (PyTorch). Not a pip package."
        ),
        component_role=component_role(),
    )

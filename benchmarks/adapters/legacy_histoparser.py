"""Legacy HistoParser tissue rule, wrapped as a runnable comparator adapter.

This adapter reproduces the original tissue-content rule from
``Sampling/sampling.py`` exactly: a pixel is "tissue" iff **all three RGB
channels are below a fixed threshold** (default 200), and the tissue fraction of
a patch is the mean of that boolean mask.

Unlike every other adapter in this package, this one genuinely runs -- it needs
only numpy -- so it produces an ``available`` record rather than a failure
record. It is the reference method for the tissue-mask/QC *agreement* benchmark
on the 720 real patch PNGs (agreement, never accuracy: there is no ground truth).
"""
from __future__ import annotations

import numpy as np


def component_role() -> str:
    """Return the pipeline stage this comparator competes at."""
    return "tissue-mask/QC (legacy RGB rule)"


def legacy_tissue_fraction(rgb_uint8_array: np.ndarray, threshold: int = 200) -> float:
    """Reproduce the legacy tissue fraction exactly.

    Mirrors ``np.all(patch < threshold, axis=-1).mean()`` from the legacy
    ``calculate_tissue_percentage`` in ``Sampling/sampling.py``.

    Args:
        rgb_uint8_array: RGB image as an ``(H, W, 3)`` uint8 array. Values are
            compared directly against ``threshold``.
        threshold: RGB cutoff below which a pixel counts as tissue; pixels at or
            above it (bright/white background) are non-tissue.

    Returns:
        The proportion of tissue pixels in ``[0.0, 1.0]``.
    """
    patch = np.asarray(rgb_uint8_array)
    return float(np.all(patch < threshold, axis=-1).mean())


def run(threshold: int = 200) -> dict:
    """Detect availability and self-test the legacy rule.

    Runs the rule on a tiny synthetic patch to confirm it executes, then returns
    an ``available`` record with the same column schema as the failure records
    produced by the other adapters.

    Args:
        threshold: RGB threshold forwarded to :func:`legacy_tissue_fraction`.

    Returns:
        A record dict with ``status == "available"``. Contains no fabricated
        benchmark metric -- only proof the method ran on a self-test array.
    """
    self_test = np.array(
        [[[0, 0, 0], [255, 255, 255]]], dtype=np.uint8
    )  # one tissue pixel, one background pixel -> fraction 0.5
    fraction = legacy_tissue_fraction(self_test, threshold=threshold)
    return {
        "comparator": "legacy_histoparser_rgb",
        "status": "available",
        "reason": f"numpy-only rule executed on self-test (fraction={fraction:.3f})",
        "version": np.__version__,
        "install_hint": "no install needed (numpy only)",
        "component_role": component_role(),
    }

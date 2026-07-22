"""Tissue-mask rules and JSON serialization safety."""
from __future__ import annotations

import json

import numpy as np

from histoparser.io.serialize import to_jsonable
from histoparser.wsi import tissue_mask as tm


def test_legacy_rgb_mask_rule():
    img = np.zeros((4, 4, 3), dtype=np.uint8)
    img[:2] = 50    # dark -> tissue
    img[2:] = 250   # bright -> background
    mask = tm.legacy_rgb_mask(img, threshold=200)
    assert mask[:2].all()
    assert not mask[2:].any()
    assert abs(tm.tissue_fraction(mask) - 0.5) < 1e-9


def test_otsu_saturation_mask_runs_and_bounds():
    rng = np.random.default_rng(0)
    img = (rng.random((16, 16, 3)) * 255).astype(np.uint8)
    mask = tm.otsu_saturation_mask(img)
    assert mask.shape == (16, 16)
    assert 0.0 <= tm.tissue_fraction(mask) <= 1.0


def test_dice_and_iou_identity_and_disjoint():
    a = np.array([[True, False], [True, False]])
    assert tm.mask_dice(a, a) == 1.0
    assert tm.mask_iou(a, a) == 1.0
    b = ~a
    assert tm.mask_dice(a, b) == 0.0


def test_to_jsonable_handles_numpy_keys_and_nan():
    obj = {np.int64(1): np.float64("nan"), "arr": np.array([1, 2, 3]),
           np.int64(2): {np.int64(3): np.float64(1.5)}}
    out = to_jsonable(obj)
    s = json.dumps(out, allow_nan=False)  # must not raise
    assert '"1": null' in s
    assert out["arr"] == [1, 2, 3]

"""Tissue detection methods and their agreement (no ground truth -> agreement only).

Two deterministic methods operate on an RGB uint8 patch/thumbnail array:

* :func:`legacy_rgb_mask` - the original rule: a pixel is tissue iff all three
  channels are below a fixed threshold (default 200). Reproduced exactly.
* :func:`otsu_saturation_mask` - a hardened alternative: Otsu threshold on the HSV
  saturation channel, which separates stained tissue from bright background more
  robustly than a fixed RGB cutoff.

Without expert annotations these can only be compared for *agreement* (never called
"accuracy"), which is what the sampling benchmark reports on the real patches.
"""
from __future__ import annotations

import numpy as np


def _to_uint8_rgb(img: np.ndarray) -> np.ndarray:
    a = np.asarray(img)
    if a.dtype != np.uint8:
        a = np.clip(a * 255.0 if a.max() <= 1.0 else a, 0, 255).astype(np.uint8)
    if a.ndim == 2:
        a = np.stack([a] * 3, axis=-1)
    return a[:, :, :3]


def legacy_rgb_mask(img: np.ndarray, *, threshold: int = 200) -> np.ndarray:
    """Legacy rule: tissue iff all RGB channels < threshold (boolean mask)."""
    a = _to_uint8_rgb(img)
    return np.all(a < threshold, axis=-1)


def _otsu(values: np.ndarray) -> float:
    """Otsu threshold on a 1-D array of intensities in [0, 255]."""
    hist, edges = np.histogram(values, bins=256, range=(0, 255))
    hist = hist.astype(float)
    total = hist.sum()
    if total == 0:
        return 0.0
    prob = hist / total
    omega = np.cumsum(prob)
    mu = np.cumsum(prob * np.arange(256))
    mu_t = mu[-1]
    with np.errstate(divide="ignore", invalid="ignore"):
        sigma_b = (mu_t * omega - mu) ** 2 / (omega * (1 - omega))
    sigma_b = np.nan_to_num(sigma_b)
    return float(np.argmax(sigma_b))


def _rgb_to_saturation(a: np.ndarray) -> np.ndarray:
    x = a.astype(float)
    cmax = x.max(axis=-1)
    cmin = x.min(axis=-1)
    with np.errstate(divide="ignore", invalid="ignore"):
        sat = np.where(cmax > 0, (cmax - cmin) / cmax, 0.0)
    return sat * 255.0


def otsu_saturation_mask(img: np.ndarray, *, min_threshold: float = 10.0) -> np.ndarray:
    """Hardened rule: Otsu threshold on HSV saturation (boolean tissue mask)."""
    a = _to_uint8_rgb(img)
    sat = _rgb_to_saturation(a)
    thr = max(_otsu(sat), min_threshold)
    return sat >= thr


def tissue_fraction(mask: np.ndarray) -> float:
    return float(mask.mean())


def mask_dice(a: np.ndarray, b: np.ndarray) -> float:
    a = a.astype(bool); b = b.astype(bool)
    denom = a.sum() + b.sum()
    if denom == 0:
        return 1.0
    return float(2.0 * (a & b).sum() / denom)


def mask_iou(a: np.ndarray, b: np.ndarray) -> float:
    a = a.astype(bool); b = b.astype(bool)
    union = (a | b).sum()
    if union == 0:
        return 1.0
    return float((a & b).sum() / union)

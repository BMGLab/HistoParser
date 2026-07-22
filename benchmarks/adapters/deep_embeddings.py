"""Deep-embedding comparator adapter (ImageNet ResNet50 mean embedding).

This adapter provides an **optional** deep baseline for the WSI-representation
stage: instead of HistoParser's interpretable handcrafted descriptors, represent
a slide by the mean of ImageNet-pretrained ResNet50 features over its patches.
It is a baseline, not a pathology foundation model, and it is never a primary
claim.

It needs both ``torch`` and ``torchvision`` (and, in practice, the patch images).
When either is missing the adapter returns a structured failure record instead
of raising. :func:`resnet50_mean_embedding` is implemented defensively: it too
falls back to a failure record (a dict) when torch/torchvision are unavailable,
rather than raising, so callers get an honest record either way.
"""
from __future__ import annotations

from collections.abc import Sequence

import numpy as np

from . import failure_record, try_import

_INSTALL_HINT = "pip install torch torchvision"


def component_role() -> str:
    """Return the pipeline stage this comparator competes at."""
    return "WSI representation via ImageNet ResNet50 mean embedding (optional baseline)"


def _detect() -> tuple[object | None, object | None, str | None]:
    """Import torch + torchvision without raising; return (torch, torchvision, error)."""
    torch, torch_err = try_import("torch")
    torchvision, tv_err = try_import("torchvision")
    if torch is None:
        return None, None, f"torch not importable ({torch_err})"
    if torchvision is None:
        return None, None, f"torchvision not importable ({tv_err})"
    return torch, torchvision, None


def resnet50_mean_embedding(
    list_of_rgb_arrays: Sequence[np.ndarray],
) -> np.ndarray | dict:
    """Mean-pool ImageNet ResNet50 features over a list of RGB patch arrays.

    For each ``(H, W, 3)`` uint8 patch, the penultimate (2048-d, post
    global-average-pool) ResNet50 features are computed, then averaged across all
    patches to yield a single slide-level embedding.

    Implemented defensively: if ``torch``/``torchvision`` are unavailable, or the
    input is empty, it returns a :func:`~benchmarks.adapters.failure_record`
    dict rather than raising. Hence the ``np.ndarray | dict`` return type.

    Args:
        list_of_rgb_arrays: Sequence of ``(H, W, 3)`` uint8 RGB patch arrays.

    Returns:
        A ``(2048,)`` float32 numpy array on success, or a failure record dict
        when the backend or inputs are missing. Never a fabricated metric.
    """
    torch, torchvision, error = _detect()
    if error is not None:
        return failure_record(
            comparator="ResNet50_ImageNet",
            reason=error,
            install_hint=_INSTALL_HINT,
            component_role=component_role(),
        )
    if len(list_of_rgb_arrays) == 0:
        return failure_record(
            comparator="ResNet50_ImageNet",
            reason="no patch arrays supplied; nothing to embed",
            install_hint=_INSTALL_HINT,
            component_role=component_role(),
        )

    # torch/torchvision are available: build a headless feature extractor.
    from torchvision import models, transforms  # local import: backend confirmed

    weights = models.ResNet50_Weights.IMAGENET1K_V2
    backbone = models.resnet50(weights=weights)
    backbone.fc = torch.nn.Identity()  # expose the 2048-d pooled features
    backbone.eval()

    preprocess = transforms.Compose(
        [
            transforms.ToTensor(),
            transforms.Resize(224, antialias=True),
            transforms.CenterCrop(224),
            transforms.Normalize(
                mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]
            ),
        ]
    )

    feats = []
    with torch.no_grad():
        for patch in list_of_rgb_arrays:
            arr = np.asarray(patch)
            if arr.dtype != np.uint8:
                arr = np.clip(arr, 0, 255).astype(np.uint8)
            tensor = preprocess(arr).unsqueeze(0)
            feats.append(backbone(tensor).squeeze(0).cpu().numpy())
    return np.mean(np.stack(feats, axis=0), axis=0).astype(np.float32)


def run(patches_dir: str | None = None) -> dict:
    """Detect the deep-embedding backend and return a record.

    Args:
        patches_dir: Optional directory of patches that would be embedded.
            Unused for detection.

    Returns:
        A failure record (``status == "unavailable"``) when torch/torchvision are
        missing, otherwise an ``available`` record noting it is an optional
        baseline that still needs patches/WSIs to produce embeddings. Never a
        fabricated metric.
    """
    torch, torchvision, error = _detect()
    if error is not None:
        return failure_record(
            comparator="ResNet50_ImageNet",
            reason=error,
            install_hint=_INSTALL_HINT,
            component_role=component_role(),
        )
    return {
        "comparator": "ResNet50_ImageNet",
        "status": "available",
        "reason": (
            "torch + torchvision importable; optional baseline can embed patches "
            "via resnet50_mean_embedding() once patch arrays are supplied"
        ),
        "version": getattr(torch, "__version__", None),
        "install_hint": _INSTALL_HINT,
        "component_role": component_role(),
    }

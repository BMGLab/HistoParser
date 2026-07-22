"""WSI metadata reading (OpenSlide) with graceful degradation.

If OpenSlide (and its system libraries) or the WSI files are unavailable, functions
raise a clear, actionable error rather than a cryptic import failure.
"""
from __future__ import annotations

from pathlib import Path


class OpenSlideUnavailableError(RuntimeError):
    """Raised when OpenSlide or its system libraries are not installed."""


def _import_openslide():
    try:
        import openslide  # type: ignore
        return openslide
    except Exception as exc:  # ImportError or OSError from missing libopenslide
        raise OpenSlideUnavailableError(
            "OpenSlide is not available. Install the Python binding AND the system "
            "library:\n  - Ubuntu: sudo apt-get install openslide-tools\n"
            "  - macOS:  brew install openslide\n  - then: pip install openslide-python\n"
            f"Underlying error: {exc}"
        ) from exc


def read_wsi_metadata(path: str | Path) -> dict:
    """Return vendor, dimensions, level count, objective power, and MPP for a WSI."""
    openslide = _import_openslide()
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(f"WSI not found: {p}")
    slide = openslide.OpenSlide(str(p))
    props = slide.properties
    def _get(key):
        return props.get(key)
    mpp_x = _get(openslide.PROPERTY_NAME_MPP_X)
    mpp_y = _get(openslide.PROPERTY_NAME_MPP_Y)
    return {
        "path": str(p),
        "vendor": _get(openslide.PROPERTY_NAME_VENDOR),
        "width": slide.dimensions[0],
        "height": slide.dimensions[1],
        "level_count": slide.level_count,
        "level_dimensions": [list(d) for d in slide.level_dimensions],
        "objective_power": _get(openslide.PROPERTY_NAME_OBJECTIVE_POWER),
        "mpp_x": float(mpp_x) if mpp_x else None,
        "mpp_y": float(mpp_y) if mpp_y else None,
    }


def patch_size_for_microns(mpp: float | None, microns: float, *, default_px: int = 1024) -> int:
    """Convert a physical field size (microns) to pixels at a given MPP.

    Returns ``default_px`` with the understanding (logged by caller) that scale is
    unharmonized when MPP is missing.
    """
    if mpp is None or mpp <= 0:
        return default_px
    return int(round(microns / mpp))

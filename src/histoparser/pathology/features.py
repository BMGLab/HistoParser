"""Stable feature dictionary for the 72 HistomicsTK nuclear descriptors.

Each feature is described by category, source, units, default aggregation, and how
degenerate/missing nuclei are handled. The dictionary is derived from the actual
columns present in the per-slide feature CSVs and the HistomicsTK feature families.
"""
from __future__ import annotations

import pandas as pd

# Category inference by column prefix.
_CATEGORY_PREFIX = {
    "Intensity.": ("intensity", "hematoxylin stain intensity within nucleus", "a.u."),
    "Orientation.": ("orientation", "nucleus orientation", "radians"),
    "Size.": ("morphometry", "nucleus size", "pixels / pixels^2"),
    "Shape.": ("morphometry", "nucleus shape descriptor", "dimensionless"),
    "Haralick.": ("texture", "Haralick GLCM texture of nuclear stain", "dimensionless"),
    "Gradient.": ("gradient", "intensity gradient magnitude statistics", "a.u."),
}


def infer_category(feature: str) -> tuple[str, str, str]:
    for prefix, meta in _CATEGORY_PREFIX.items():
        if feature.startswith(prefix):
            return meta
    if feature.startswith("Shape.FSD"):
        return ("fourier_shape", "Fourier shape descriptor", "dimensionless")
    return ("other", "unclassified", "")


def build_feature_dictionary(feature_columns: list[str]) -> pd.DataFrame:
    """Return a tidy feature dictionary for the given feature columns."""
    rows = []
    for f in feature_columns:
        category, source, units = infer_category(f)
        rows.append({
            "feature": f,
            "category": category,
            "source": f"HistomicsTK compute_*_features ({source})",
            "units": units,
            "default_aggregation": "mean over nuclei -> mean over patches (slide) -> patient",
            "missing_handling": "NaN skipped in aggregation; degenerate nuclei (area<min) excluded upstream",
        })
    return pd.DataFrame(rows)


# Standardized region/modality tags are not needed for histology; feature
# categories used across the analysis:
FEATURE_CATEGORIES = ["intensity", "orientation", "morphometry", "texture",
                      "gradient", "fourier_shape"]

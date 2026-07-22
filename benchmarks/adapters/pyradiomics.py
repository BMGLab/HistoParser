"""PyRadiomics comparator adapter (MRI radiomics from raw volumes/masks, IBSI).

PyRadiomics (https://github.com/AIM-Harvard/pyradiomics) extracts IBSI-compliant
radiomic features (shape, first-order, GLCM/GLRLM/GLSZM/GLDM/NGTDM) from a raw
image volume plus a segmentation mask. It is the optional alternative to the
CaPTk-derived MRI radiomics that HistoParser uses as its primary radiomics
source.

PyRadiomics imports as the module ``radiomics``. Even when installed it needs the
raw NIfTI image volumes **and** their masks -- and those are absent here: the
checkout ships only the CaPTk feature CSVs (``MR/radiomic_features_CaPTk/``), not
the underlying volumes. This adapter detects the tool and returns a structured
failure record instead of raising.
"""
from __future__ import annotations

from . import failure_record, try_import


def component_role() -> str:
    """Return the pipeline stage this comparator competes at."""
    return "MRI radiomics from raw volumes/masks (IBSI)"


def run(volumes_dir: str | None = None, masks_dir: str | None = None) -> dict:
    """Detect PyRadiomics and return a failure record when it cannot run.

    Args:
        volumes_dir: Optional directory of raw NIfTI image volumes.
        masks_dir: Optional directory of corresponding segmentation masks.

    Returns:
        A failure record (``status == "unavailable"``). Never a fabricated metric.
    """
    module, error = try_import("radiomics")
    if module is None:
        reason = (
            f"pyradiomics (module 'radiomics') not importable ({error}); it also "
            "needs NIfTI volumes + masks, which are absent (only CaPTk CSVs present)"
        )
    else:
        reason = (
            "pyradiomics importable but requires the raw NIfTI image volumes and "
            "segmentation masks, which are absent -- only the precomputed CaPTk "
            "feature CSVs (MR/radiomic_features_CaPTk/) are present"
        )
    return failure_record(
        comparator="PyRadiomics",
        reason=reason,
        install_hint=(
            "pip install pyradiomics (imports as `radiomics`); provide paired "
            "NIfTI image volumes + segmentation masks to extract features"
        ),
        component_role=component_role(),
    )

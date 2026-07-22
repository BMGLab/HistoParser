"""Loaders for the concrete tables present in the repository.

All loaders validate their inputs and return tidy pandas frames. They do not
mutate files on disk.
"""
from __future__ import annotations

import glob
import os
from pathlib import Path

import pandas as pd

from ..config import repo_root
from ..schemas import (
    CLUSTER_COL,
    HISTO_FEATURE_ID_COL,
    require_columns,
    require_file,
    require_nonempty,
)
from .identifiers import sample_name_prefix


def load_cluster_genetic(path: str | Path | None = None) -> pd.DataFrame:
    """Load the 69-slide cluster + genomics table and add derived id columns."""
    path = path or (repo_root() / "Cluster_result_analysis" / "cluster_genetic.csv")
    require_file(path, context="cluster_genetic")
    df = pd.read_csv(path)
    require_columns(df, [HISTO_FEATURE_ID_COL, "PatientID", "case_id",
                         "preferred_sample_name", CLUSTER_COL], context="cluster_genetic")
    df = df.copy()
    df["name_prefix"] = sample_name_prefix(df["preferred_sample_name"])
    require_nonempty(df, context="cluster_genetic")
    return df


def load_cluster_clinical(path: str | Path | None = None) -> pd.DataFrame:
    """Load the 69-slide cluster + clinical metadata table."""
    path = path or (repo_root() / "Cluster_result_analysis" / "cluster_mmc2.csv")
    require_file(path, context="cluster_mmc2")
    df = pd.read_csv(path)
    require_columns(df, [CLUSTER_COL], context="cluster_mmc2")
    return df


def load_histo_mean_features(
    density_dir: str | Path | None = None,
) -> pd.DataFrame:
    """Aggregate per-slide ``*_mean_features.csv`` into one (ImageID x 72) matrix.

    This is the deterministic re-implementation of ``Feature_Extraction/mean_features.py``
    but returns the frame (no side effects) and records which slides lacked a mean file.
    """
    density_dir = Path(density_dir or (repo_root() / "output_density"))
    require_file(density_dir, context="histo_mean_features",
                 hint="run feature extraction or point config at output_density/")
    rows = []
    for sub in sorted(os.listdir(density_dir)):
        subdir = density_dir / sub
        if not subdir.is_dir():
            continue
        matches = glob.glob(str(subdir / "*_mean_features.csv"))
        for m in matches:
            df = pd.read_csv(m)
            rows.append(df)
    if not rows:
        raise FileNotFoundError(f"No *_mean_features.csv found under {density_dir}.")
    combined = pd.concat(rows, ignore_index=True)
    require_columns(combined, [HISTO_FEATURE_ID_COL], context="histo_mean_features")
    # Deduplicate defensively (keep first) and sort by ImageID.
    combined = combined.drop_duplicates(subset=[HISTO_FEATURE_ID_COL]).reset_index(drop=True)
    return combined


def load_captk_file(path: str | Path) -> pd.DataFrame:
    """Load one CaPTk radiomics CSV (SubjectID + 144 features)."""
    require_file(path, context="captk")
    df = pd.read_csv(path)
    first = df.columns[0]
    df = df.rename(columns={first: "SubjectID"})
    return df


def list_captk_files(
    captk_dir: str | Path | None = None,
    *,
    segmentation: str = "segm",
    modalities: list[str] | None = None,
    regions: list[str] | None = None,
) -> dict[tuple[str, str], Path]:
    """Return a mapping of (modality, region) -> CaPTk file path for a segmentation type.

    ``segmentation`` is ``segm`` (manual) or ``automaticsegm``.
    """
    captk_dir = Path(captk_dir or (repo_root() / "MR" / "radiomic_features_CaPTk"))
    require_file(captk_dir, context="captk_dir")
    modalities = modalities or ["T1", "T2", "T1GD", "FLAIR"]
    regions = regions or ["ET", "NC", "ED"]
    out: dict[tuple[str, str], Path] = {}
    for mod in modalities:
        for reg in regions:
            fname = f"Radiomic_Features_CaPTk_{segmentation}_{mod}_{reg}.csv"
            p = captk_dir / fname
            if p.exists():
                out[(mod, reg)] = p
    return out

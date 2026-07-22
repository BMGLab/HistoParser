"""Reconstruct the radiomics prediction dataset from repository data.

The manuscript describes "38 image/cluster observations from 18 unique patients".
This is reconstructable exactly:

* 18 MRI subjects (``SubjectID``) each map to a legacy ``PatientID``
  (manifest ``data/manifests/radiomics_id_map.tsv``, provenance: HistoandMR/all_features.py).
* Each PatientID has 1-3 histology slides in ``cluster_genetic.csv``, each with its
  own morphology ``Cluster``.
* An *observation* is a (SubjectID, ImageID, Cluster) triple; the MRI feature vector
  is shared across a subject's observations. This yields 38 rows / 18 groups.

Because a patient's slides can carry *different* clusters (e.g. one subject has
slides in clusters 1, 3 and 4), the target is genuinely ambiguous at the patient
level. That ambiguity is recorded, not hidden.
"""
from __future__ import annotations

import dataclasses
from pathlib import Path

import numpy as np
import pandas as pd

from ..config import repo_root
from ..io.loaders import list_captk_files, load_captk_file, load_cluster_genetic
from ..schemas import require_file


@dataclasses.dataclass
class RadiomicsDataset:
    X: pd.DataFrame                 # observation x feature (region-prefixed columns)
    y: np.ndarray                   # cluster label per observation
    groups: np.ndarray             # SubjectID per observation (LOPO group)
    image_ids: np.ndarray          # ImageID per observation
    feature_cols: list[str]
    region_of: dict[str, str]      # feature -> region
    modality_of: dict[str, str]    # feature -> modality
    meta: dict

    def region_subset(self, region: str) -> tuple[pd.DataFrame, list[str]]:
        cols = [c for c in self.feature_cols if self.region_of.get(c) == region]
        return self.X[cols], cols


def load_id_map(path: str | Path | None = None) -> pd.DataFrame:
    path = path or (repo_root() / "data" / "manifests" / "radiomics_id_map.tsv")
    require_file(path, context="radiomics_id_map",
                 hint="run scripts to regenerate or restore data/manifests/radiomics_id_map.tsv")
    return pd.read_csv(path, sep="\t")


def build_radiomics_dataset(
    *,
    segmentation: str = "automaticsegm",
    modalities: list[str] | None = None,
    regions: list[str] | None = None,
    captk_dir: str | Path | None = None,
) -> RadiomicsDataset:
    """Reconstruct the 38-observation / 18-patient radiomics dataset.

    ``segmentation='automaticsegm'`` (default) covers all ET/NC/ED regions for the
    18 subjects (with occasional per-file missingness handled downstream by in-fold
    imputation) and reproduces the manuscript's 38 observations. ``segmentation='segm'``
    (manual) only covers 6 subjects and is offered as a labelled sensitivity.
    The legacy ``cleaned_subjects_data.csv`` covers ET+ED only (NC dropped by legacy
    dropna); use :func:`build_radiomics_from_cleaned` for exact legacy reproduction.
    """
    modalities = modalities or ["T1", "T2", "T1GD", "FLAIR"]
    regions = regions or ["ET", "NC", "ED"]
    id_map = load_id_map()
    cg = load_cluster_genetic()

    # 1. Observations: join 18 subjects -> all their slides + clusters.
    obs = id_map.merge(cg[["ImageID", "PatientID", "Cluster"]], on="PatientID", how="inner")
    obs = obs.rename(columns={"ImageID": "ImageID_obs"})
    obs = obs.sort_values(["SubjectID", "ImageID_obs"]).reset_index(drop=True)

    # 2. Wide MRI feature matrix per SubjectID (region-prefixed columns).
    #    Reindex every file onto the full 18-subject index so no observation is
    #    dropped for per-file missingness; NaNs are imputed inside CV folds.
    files = list_captk_files(captk_dir, segmentation=segmentation, modalities=modalities, regions=regions)
    if not files:
        raise FileNotFoundError(
            f"No CaPTk files for segmentation={segmentation}, modalities={modalities}, regions={regions}."
        )
    all_subjects = id_map["SubjectID"].tolist()
    region_of: dict[str, str] = {}
    modality_of: dict[str, str] = {}
    frames: list[pd.DataFrame] = []
    for (mod, reg), path in files.items():
        f = load_captk_file(path)
        f = f[f["SubjectID"].isin(all_subjects)].copy()
        feat_cols = [c for c in f.columns if c != "SubjectID"]
        rename = {c: f"{mod}_{reg}__{c}" for c in feat_cols}
        f = f.rename(columns=rename).set_index("SubjectID").reindex(all_subjects)
        for c in rename.values():
            region_of[c] = reg
            modality_of[c] = mod
        frames.append(f)
    mri = pd.concat(frames, axis=1)

    # 3. Align observations to MRI features (broadcast per subject; keep all 38 rows).
    X = obs.merge(mri, left_on="SubjectID", right_index=True, how="left")
    feature_cols = list(region_of.keys())
    X_features = X[feature_cols].apply(pd.to_numeric, errors="coerce")

    # 4. Record label ambiguity + per-subject missingness.
    amb = (obs.groupby("SubjectID")["Cluster"].nunique() > 1)
    subj_all_nan = mri.isna().all(axis=1)
    meta = {
        "n_observations": int(len(X)),
        "n_subjects": int(X["SubjectID"].nunique()),
        "segmentation": segmentation,
        "modalities": modalities,
        "regions": regions,
        "n_features_total": len(feature_cols),
        "overall_feature_nan_fraction": round(float(X_features.isna().mean().mean()), 4),
        "cluster_distribution": obs["Cluster"].value_counts().sort_index().to_dict(),
        "subjects_with_conflicting_cluster": int(amb.sum()),
        "conflicting_subject_ids": amb.index[amb].tolist(),
        "subjects_fully_missing_mri": subj_all_nan.index[subj_all_nan].tolist(),
    }
    return RadiomicsDataset(
        X=X_features.reset_index(drop=True),
        y=X["Cluster"].to_numpy(),
        groups=X["SubjectID"].to_numpy(),
        image_ids=X["ImageID_obs"].to_numpy(),
        feature_cols=feature_cols,
        region_of=region_of,
        modality_of=modality_of,
        meta=meta,
    )


def build_radiomics_from_cleaned(
    *,
    modalities: tuple[str, ...] = ("T1", "T2", "T1GD", "FLAIR"),
    regions: tuple[str, ...] = ("ET", "ED"),
    cleaned_path: str | Path | None = None,
) -> RadiomicsDataset:
    """Legacy-faithful reconstruction from ``MR/cleaned_subjects_data.csv``.

    This mirrors exactly what the original scripts had available: 18 subjects, but
    only ET and ED regions survive the legacy ``dropna`` (NC region is absent). Used
    as a labelled legacy comparator. Region/modality are parsed from column names.
    """
    cleaned_path = cleaned_path or (repo_root() / "MR" / "cleaned_subjects_data.csv")
    require_file(cleaned_path, context="cleaned_subjects_data")
    cs = pd.read_csv(cleaned_path)
    id_map = load_id_map()
    cg = load_cluster_genetic()
    obs = id_map.merge(cg[["ImageID", "PatientID", "Cluster"]], on="PatientID", how="inner")
    obs = obs.rename(columns={"ImageID": "ImageID_obs"}).sort_values(
        ["SubjectID", "ImageID_obs"]).reset_index(drop=True)

    region_set, mod_set = set(regions), set(modalities)
    region_of, modality_of = {}, {}
    keep = []
    for c in cs.columns:
        if c == "SubjectID":
            continue
        parts = c.split("_")
        reg = next((p for p in parts if p in region_set), None)
        if reg is None:
            continue
        mod = "_".join(parts[: parts.index(reg)])
        if mod in mod_set:
            keep.append(c)
            region_of[c] = reg
            modality_of[c] = mod
    mri = cs.set_index("SubjectID")[keep]
    X = obs.merge(mri, left_on="SubjectID", right_index=True, how="inner")
    Xf = X[keep].apply(pd.to_numeric, errors="coerce")
    amb = (obs.groupby("SubjectID")["Cluster"].nunique() > 1)
    meta = {
        "source": "cleaned_subjects_data.csv (legacy)",
        "n_observations": int(len(X)),
        "n_subjects": int(X["SubjectID"].nunique()),
        "regions": list(regions),
        "modalities": list(modalities),
        "n_features_total": len(keep),
        "cluster_distribution": X["Cluster"].value_counts().sort_index().to_dict(),
        "subjects_with_conflicting_cluster": int(amb.sum()),
        "note": "NC region absent in legacy cleaned data (dropped by legacy dropna).",
    }
    return RadiomicsDataset(
        X=Xf.reset_index(drop=True), y=X["Cluster"].to_numpy(), groups=X["SubjectID"].to_numpy(),
        image_ids=X["ImageID_obs"].to_numpy(), feature_cols=keep, region_of=region_of,
        modality_of=modality_of, meta=meta,
    )

"""Feature aggregation at patch, slide, and patient levels.

The legacy density pipeline downsampled every category to the minimum nuclei count
and mixed feature categories as rows (issue 5). Here aggregation is explicit and
configurable: per-slide mean (and optional robust summaries) computed feature-wise,
then patient-level aggregation with a documented weighting.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

ROBUST_SUMMARIES = ["mean", "median", "std", "iqr"]


def slide_matrix(mean_features: pd.DataFrame, *, id_col: str = "ImageID") -> tuple[pd.DataFrame, list[str]]:
    """Return the (slide x feature) matrix and the feature column list."""
    feature_cols = [c for c in mean_features.columns if c != id_col]
    numeric = mean_features[feature_cols].apply(pd.to_numeric, errors="coerce")
    out = pd.concat([mean_features[[id_col]], numeric], axis=1)
    return out, feature_cols


def aggregate_to_patient(
    slide_df: pd.DataFrame,
    id_map: pd.DataFrame,
    feature_cols: list[str],
    *,
    slide_id_col: str = "ImageID",
    patient_key: str = "PatientID",
    summaries: list[str] | None = None,
    weight_by_nuclei: bool = False,
    nuclei_counts: dict | None = None,
) -> pd.DataFrame:
    """Aggregate slide-level features to patient level.

    By default every slide contributes equally (mean over slides), so patients with
    many slides do not dominate. ``weight_by_nuclei`` (with ``nuclei_counts``) enables
    an explicitly-labelled alternative weighting.
    """
    summaries = summaries or ["mean"]
    merged = slide_df.merge(id_map[[slide_id_col, patient_key]], on=slide_id_col, how="inner")
    rows = []
    for pid, grp in merged.groupby(patient_key):
        rec: dict = {patient_key: pid, "n_slides": len(grp)}
        vals = grp[feature_cols].to_numpy(dtype=float)
        if weight_by_nuclei and nuclei_counts is not None:
            w = np.array([nuclei_counts.get(s, 1.0) for s in grp[slide_id_col]], dtype=float)
            w = w / w.sum() if w.sum() > 0 else np.ones(len(w)) / len(w)
        else:
            w = np.ones(len(grp)) / len(grp)
        for j, f in enumerate(feature_cols):
            col = vals[:, j]
            if "mean" in summaries:
                rec[f] = float(np.nansum(col * w))
            if "median" in summaries:
                rec[f"{f}__median"] = float(np.nanmedian(col))
            if "std" in summaries:
                rec[f"{f}__std"] = float(np.nanstd(col))
            if "iqr" in summaries:
                rec[f"{f}__iqr"] = float(np.nanpercentile(col, 75) - np.nanpercentile(col, 25))
        rows.append(rec)
    return pd.DataFrame(rows)


def patient_ranking_shift(agg_a: pd.DataFrame, agg_b: pd.DataFrame, feature: str,
                          patient_key: str = "PatientID") -> float:
    """Spearman correlation of patient rankings on ``feature`` under two aggregations."""
    from scipy.stats import spearmanr
    m = agg_a[[patient_key, feature]].merge(agg_b[[patient_key, feature]], on=patient_key,
                                            suffixes=("_a", "_b"))
    if len(m) < 3:
        return float("nan")
    rho, _ = spearmanr(m[f"{feature}_a"], m[f"{feature}_b"])
    return float(rho)

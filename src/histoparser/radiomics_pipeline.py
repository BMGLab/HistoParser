"""Full radiomics -> cluster prediction benchmark orchestration.

Runs, per region (ET/NC/ED):
* baselines + models under LOPO nested CV (historical target),
* subject-cluster bootstrap CIs and a subject-aware permutation null for the
  prespecified primary model+metric,
* fold-wise feature-selection frequencies,
* a labelled 4-class vs 3-class (merge clusters 1+4) sensitivity,
* an inductive-target sensitivity (cluster learned on training patients only,
  held-out histology assigned to frozen centroids, Hungarian-aligned),
* a legacy comparison using the ET+ED-only cleaned MRI matrix.

All numbers are written to reports/metrics and reports/tables.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from .analysis.clustering import merge_clusters, ward_labels_k
from .config import Config, repo_root
from .io import loaders
from .io.serialize import to_jsonable
from .logging_utils import get_logger
from .radiomics import nested_cv as ncv
from .radiomics.importers import build_radiomics_dataset, build_radiomics_from_cleaned
from .radiomics.modeling import MODEL_NAMES

LOG = get_logger("histoparser.radiomics")


def _mdir() -> Path:
    d = repo_root() / "reports" / "metrics"
    d.mkdir(parents=True, exist_ok=True)
    return d


def _tdir() -> Path:
    d = repo_root() / "reports" / "tables"
    d.mkdir(parents=True, exist_ok=True)
    return d


def run_radiomics(cfg: Config) -> dict:
    p = cfg.params
    k_features = int(p.get("radiomics_k_features", 15))
    n_boot = int(p.get("bootstrap_radiomics", 2000))
    n_perm = int(p.get("permutations", 1000))
    seed = int(cfg.get("params.seeds.numpy", 20240722))
    regions = list(p.get("regions", ["ET", "NC", "ED"]))
    primary_model = str(p.get("primary_model", "logreg_l2"))
    primary_metric = str(p.get("primary_metric", "balanced_accuracy"))

    ds = build_radiomics_dataset(segmentation=str(p.get("segmentation", "automaticsegm")))
    out: dict[str, Any] = {"dataset_meta": ds.meta, "regions": regions,
                           "k_features": k_features, "primary_model": primary_model,
                           "primary_metric": primary_metric}

    perf_rows: list[dict] = []
    sel_rows: list[dict] = []
    ci_records: list[dict] = []
    confusions: dict[str, Any] = {}

    for region in regions:
        Xr, cols = ds.region_subset(region)
        if len(cols) == 0:
            LOG.warning("region %s has no features; skipping", region)
            continue
        for model in MODEL_NAMES:
            res = ncv.run_region_model(Xr, ds.y, ds.groups, model_name=model, region=region,
                                       k_features=k_features, random_state=seed)
            for level, m in [("observation", res.obs_metrics), ("patient", res.patient_metrics)]:
                perf_rows.append({"region": region, "model": model, "level": level,
                                  **{k: v for k, v in m.items()
                                     if k not in ("confusion_matrix", "classes")}})
            confusions[f"{region}:{model}"] = {
                "classes": res.classes, "observation": res.obs_metrics["confusion_matrix"]}
            # Fold-wise selection frequency (skip trivial baselines).
            if model not in ("majority", "stratified"):
                for fname, fr in res.selected_frequency.items():
                    sel_rows.append({"region": region, "model": model, "feature": fname,
                                     "modality": ds.modality_of.get(fname, ""), "frequency": fr})
            # Bootstrap CIs for the primary model.
            if model == primary_model:
                for level in ["observation", "patient"]:
                    ci = ncv.bootstrap_ci_subjects(res, metric=primary_metric, level=level,
                                                   n_boot=n_boot, random_state=int(seed) + 1)
                    ci["region"] = region
                    ci_records.append(ci)

        # Permutation null for the primary model+metric in this region.
        perm = ncv.permutation_test(Xr, ds.y, ds.groups, model_name=primary_model,
                                    metric=primary_metric, k_features=k_features,
                                    n_perm=n_perm, random_state=int(seed) + 2)
        perm["region"] = region
        out.setdefault("permutation", []).append(perm)

    pd.DataFrame(perf_rows).to_csv(_tdir() / "radiomics_performance.tsv", sep="\t", index=False)
    if sel_rows:
        sel_df = pd.DataFrame(sel_rows).sort_values(["region", "model", "frequency"],
                                                    ascending=[True, True, False])
        sel_df.to_csv(_tdir() / "radiomics_selection_frequency.tsv", sep="\t", index=False)
        # Region/modality contribution summary from selection frequency.
        contrib = (sel_df[sel_df["model"] == primary_model]
                   .groupby(["region", "modality"])["frequency"].mean().reset_index())
        contrib.to_csv(_tdir() / "radiomics_modality_contribution.tsv", sep="\t", index=False)
    pd.DataFrame(ci_records).to_csv(_tdir() / "radiomics_primary_ci.tsv", sep="\t", index=False)
    out["primary_ci"] = ci_records
    out["confusions"] = confusions

    # 4-class vs 3-class (merge clusters 1 and 4) sensitivity.
    out["class_scheme_sensitivity"] = _class_scheme_sensitivity(
        ds, regions, primary_model, primary_metric, k_features, seed)

    # Inductive-target sensitivity.
    out["inductive_target"] = _inductive_sensitivity(
        ds, regions, primary_model, primary_metric, k_features, seed)

    # Legacy ET+ED-only comparison (optimism / coverage).
    out["legacy_cleaned_comparison"] = _legacy_comparison(primary_model, primary_metric,
                                                          k_features, seed)

    with (_mdir() / "radiomics.json").open("w", encoding="utf-8") as fh:
        json.dump(to_jsonable(out), fh, indent=2, allow_nan=False)
    LOG.info("wrote reports/metrics/radiomics.json")
    return _brief(out)


def _class_scheme_sensitivity(ds, regions, model, metric, k_features, seed) -> dict:
    y3 = merge_clusters(ds.y.astype(int), [[1, 4]])
    res = {}
    for region in regions:
        Xr, cols = ds.region_subset(region)
        if not cols:
            continue
        r4 = ncv.run_region_model(Xr, ds.y, ds.groups, model_name=model, region=region,
                                  k_features=k_features, random_state=seed)
        r3 = ncv.run_region_model(Xr, y3, ds.groups, model_name=model, region=region,
                                  k_features=k_features, random_state=seed)
        res[region] = {
            "4class": r4.obs_metrics[metric],
            "3class_merge_1_4": r3.obs_metrics[metric],
            "note": "3-class merge is exploratory/performance-driven, not biologically validated.",
        }
    return res


def _inductive_sensitivity(ds, regions, model, metric, k_features, seed) -> dict:
    """Learn histology clusters on training patients only, assign held-out via centroids.

    For each outer fold we re-derive the target from *training* histology, freeze the
    centroids, assign the held-out subject's slides to the nearest centroid, then
    evaluate MRI prediction. Reports feasibility and metric vs the historical target.
    """
    from scipy.optimize import linear_sum_assignment
    from sklearn.preprocessing import StandardScaler

    histo = loaders.load_histo_mean_features()
    hcols = [c for c in histo.columns if c != "ImageID"]
    hmap = histo.set_index("ImageID")[hcols].apply(pd.to_numeric, errors="coerce")
    # Reference labelling on all slides for Hungarian alignment.
    Xall = hmap.reindex(ds.image_ids).to_numpy()
    ref_all = ward_labels_k(np.nan_to_num(Xall), 4)

    from sklearn.model_selection import LeaveOneGroupOut
    logo = LeaveOneGroupOut()
    result = {}
    for region in regions:
        Xr, cols = ds.region_subset(region)
        if not cols:
            continue
        y_ind = np.array(ds.y, dtype=int).copy()
        feasible_folds = 0
        for tr, te in logo.split(Xr, ds.y, ds.groups):
            imgs_tr = ds.image_ids[tr]
            Xtr = np.nan_to_num(hmap.reindex(imgs_tr).to_numpy())
            scaler = StandardScaler().fit(Xtr)
            lab_tr = ward_labels_k(scaler.transform(Xtr), 4)
            # centroids per training cluster
            cents = {c: scaler.transform(Xtr)[lab_tr == c].mean(axis=0)
                     for c in np.unique(lab_tr)}
            # align training clusters to reference via Hungarian
            ref_tr = ref_all[tr]
            mapping = _align(lab_tr, ref_tr, linear_sum_assignment)
            # assign held-out slides to nearest centroid, then remap
            imgs_te = ds.image_ids[te]
            Xte = scaler.transform(np.nan_to_num(hmap.reindex(imgs_te).to_numpy()))
            for pos, i in enumerate(te):
                dists = {c: np.linalg.norm(Xte[pos] - v) for c, v in cents.items()}
                nearest = min(dists, key=dists.get)
                y_ind[i] = mapping.get(nearest, nearest)
            if len(np.unique(lab_tr)) >= 3:
                feasible_folds += 1
        r = ncv.run_region_model(Xr, y_ind, ds.groups, model_name=model, region=region,
                                 k_features=k_features, random_state=seed)
        rh = ncv.run_region_model(Xr, ds.y, ds.groups, model_name=model, region=region,
                                  k_features=k_features, random_state=seed)
        result[region] = {
            "inductive_metric": r.obs_metrics[metric],
            "historical_metric": rh.obs_metrics[metric],
            "feasible_folds_ge3_classes": feasible_folds,
            "n_folds": r.n_folds,
        }
    return result


def _align(new_lab, ref_lab, lsa) -> dict:
    new_ids = sorted(np.unique(new_lab))
    ref_ids = sorted(np.unique(ref_lab))
    cost = np.zeros((len(new_ids), len(ref_ids)))
    for a, nl in enumerate(new_ids):
        for b, rl in enumerate(ref_ids):
            cost[a, b] = -np.sum((new_lab == nl) & (ref_lab == rl))
    row, col = lsa(cost)
    return {new_ids[r]: ref_ids[c] for r, c in zip(row, col)}


def _legacy_comparison(model, metric, k_features, seed) -> dict:
    """ET+ED-only legacy cleaned matrix vs automaticsegm (coverage/optimism note)."""
    try:
        ds = build_radiomics_from_cleaned()
    except Exception as e:  # noqa: BLE001
        return {"status": "unavailable", "reason": str(e)}
    res = {}
    for region in ["ET", "ED"]:
        Xr, cols = ds.region_subset(region)
        if not cols:
            continue
        r = ncv.run_region_model(Xr, ds.y, ds.groups, model_name=model, region=region,
                                 k_features=k_features, random_state=seed)
        res[region] = r.obs_metrics[metric]
    res["note"] = "Legacy cleaned data lacks NC region entirely; ET+ED only."
    return res


def _brief(out: dict) -> dict:
    return {
        "dataset_meta": out["dataset_meta"],
        "primary_model": out["primary_model"],
        "primary_metric": out["primary_metric"],
        "primary_ci": out["primary_ci"],
        "permutation": out.get("permutation", []),
        "class_scheme_sensitivity": out["class_scheme_sensitivity"],
        "inductive_target": out["inductive_target"],
        "legacy_cleaned_comparison": out["legacy_cleaned_comparison"],
    }


def _default(o):
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.floating,)):
        return None if np.isnan(o) else float(o)
    if isinstance(o, np.ndarray):
        return o.tolist()
    if isinstance(o, (np.bool_,)):
        return bool(o)
    return str(o)

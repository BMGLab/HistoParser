"""Leave-one-person-out nested cross-validation for radiomics -> cluster prediction.

Guarantees (unit-tested):
* Outer CV = LeaveOneGroupOut on SubjectID: all of a subject's observations are
  held out together (no patient leakage).
* Every learned transform (variance filter, imputation, scaling, feature selection,
  model) is fit only on the outer-training fold via a scikit-learn Pipeline.
* Out-of-fold predictions are the sole basis for observation- and patient-level
  metrics and confusion matrices.
* Uncertainty is a subject-cluster bootstrap (resample subjects, not observations).
* A subject-aware label-permutation null quantifies chance performance.
"""
from __future__ import annotations

import dataclasses

import numpy as np
import pandas as pd
from sklearn.model_selection import LeaveOneGroupOut

from ..evaluation.predictive_metrics import compute_metrics
from .modeling import make_estimator, selected_feature_names


@dataclasses.dataclass
class LOPOResult:
    model: str
    region: str
    classes: list
    oof_pred: np.ndarray
    oof_proba: np.ndarray
    y_true: np.ndarray
    groups: np.ndarray
    obs_metrics: dict
    patient_metrics: dict
    patient_true: np.ndarray
    patient_pred: np.ndarray
    patient_ambiguous: np.ndarray
    selected_frequency: dict
    n_folds: int


def _fit_predict_lopo(X, y, groups, model_name, k_features, random_state):
    """Run LOPO, return OOF proba/pred over the union of training classes."""
    logo = LeaveOneGroupOut()
    classes = sorted(np.unique(y).tolist())
    n = len(y)
    oof_proba = np.full((n, len(classes)), np.nan)
    oof_pred = np.empty(n, dtype=object)
    selected_counts: dict[str, int] = {}
    feature_cols = list(X.columns)
    n_folds = 0
    for train_idx, test_idx in logo.split(X, y, groups):
        n_folds += 1
        Xtr, ytr = X.iloc[train_idx], y[train_idx]
        k = min(k_features, Xtr.shape[1])
        pipe = make_estimator(model_name, k_features=k, random_state=random_state)
        pipe.fit(Xtr, ytr)
        proba = _predict_proba_aligned(pipe, X.iloc[test_idx], classes)
        oof_proba[test_idx] = proba
        oof_pred[test_idx] = [classes[i] for i in np.argmax(proba, axis=1)]
        # Record which features this fold's model selected.
        if model_name not in ("majority", "stratified"):
            for f in selected_feature_names(pipe, feature_cols):
                selected_counts[f] = selected_counts.get(f, 0) + 1
    freq = {f: c / n_folds for f, c in selected_counts.items()}
    return classes, oof_pred.astype(y.dtype if hasattr(y, "dtype") else object), oof_proba, freq, n_folds


def _predict_proba_aligned(pipe, Xte, classes) -> np.ndarray:
    """Return probabilities aligned to ``classes`` (missing classes -> 0 column)."""
    model_classes = list(pipe.classes_)
    if hasattr(pipe, "predict_proba"):
        raw = pipe.predict_proba(Xte)
    else:  # fall back to hard predictions as one-hot
        preds = pipe.predict(Xte)
        raw = np.zeros((len(preds), len(model_classes)))
        for i, p in enumerate(preds):
            raw[i, model_classes.index(p)] = 1.0
    out = np.zeros((Xte.shape[0], len(classes)))
    for j, c in enumerate(classes):
        if c in model_classes:
            out[:, j] = raw[:, model_classes.index(c)]
    return out


def _patient_aggregate(oof_proba, y_true, groups, classes):
    """Aggregate to patient level: mean predicted probability per subject.

    Patient true label = majority slide cluster (ties flagged ambiguous). Returns
    (patient_true, patient_pred, ambiguous_flags) aligned to sorted unique groups.
    """
    df = pd.DataFrame({"group": groups, "y": y_true})
    proba_df = pd.DataFrame(oof_proba, columns=[f"p{c}" for c in classes])
    proba_df["group"] = groups
    subj = sorted(pd.unique(groups))
    ptrue, ppred, amb = [], [], []
    for s in subj:
        mask = df["group"] == s
        vals = df.loc[mask, "y"].value_counts()
        top = vals.max()
        winners = vals[vals == top].index.tolist()
        ptrue.append(sorted(winners)[0])
        amb.append(len(winners) > 1)
        mean_p = proba_df.loc[proba_df["group"] == s, [f"p{c}" for c in classes]].mean().to_numpy()
        ppred.append(classes[int(np.argmax(mean_p))])
    return np.array(ptrue), np.array(ppred), np.array(amb), subj


def run_region_model(
    X: pd.DataFrame,
    y: np.ndarray,
    groups: np.ndarray,
    *,
    model_name: str,
    region: str,
    k_features: int = 15,
    random_state: int = 20240722,
) -> LOPOResult:
    """Run one model on one region and compute all metrics."""
    classes, oof_pred, oof_proba, freq, n_folds = _fit_predict_lopo(
        X, y, groups, model_name, k_features, random_state)
    obs_metrics = compute_metrics(y, oof_pred, oof_proba, classes)
    ptrue, ppred, amb, _ = _patient_aggregate(oof_proba, y, groups, classes)
    patient_metrics = compute_metrics(ptrue, ppred, None, classes)
    return LOPOResult(
        model=model_name, region=region, classes=classes, oof_pred=oof_pred,
        oof_proba=oof_proba, y_true=y, groups=groups, obs_metrics=obs_metrics,
        patient_metrics=patient_metrics, patient_true=ptrue, patient_pred=ppred,
        patient_ambiguous=amb, selected_frequency=freq, n_folds=n_folds,
    )


def bootstrap_ci_subjects(
    result: LOPOResult,
    *,
    metric: str = "balanced_accuracy",
    level: str = "observation",
    n_boot: int = 2000,
    random_state: int = 12345,
) -> dict:
    """Subject-cluster bootstrap CI for a metric (resample SUBJECTS, not observations)."""
    rng = np.random.default_rng(random_state)
    subjects = np.array(sorted(pd.unique(result.groups)))
    vals = []
    if level == "observation":
        g_to_idx = {s: np.where(result.groups == s)[0] for s in subjects}
        for _ in range(n_boot):
            chosen = rng.choice(subjects, size=len(subjects), replace=True)
            idx = np.concatenate([g_to_idx[s] for s in chosen])
            m = compute_metrics(result.y_true[idx], result.oof_pred[idx],
                                result.oof_proba[idx], result.classes)
            if m.get(metric) is not None:
                vals.append(m[metric])
    else:  # patient level
        pt, pp = result.patient_true, result.patient_pred
        for _ in range(n_boot):
            sel = rng.integers(0, len(pt), size=len(pt))
            m = compute_metrics(pt[sel], pp[sel], None, result.classes)
            if m.get(metric) is not None:
                vals.append(m[metric])
    if len(vals) < 10:
        return {"metric": metric, "level": level, "point": None, "ci": [None, None],
                "reason": "insufficient valid bootstrap samples"}
    point = result.obs_metrics[metric] if level == "observation" else result.patient_metrics[metric]
    return {
        "metric": metric, "level": level, "point": point,
        "ci": [float(np.percentile(vals, 2.5)), float(np.percentile(vals, 97.5))],
        "n_boot_valid": len(vals),
    }


def permutation_test(
    X: pd.DataFrame,
    y: np.ndarray,
    groups: np.ndarray,
    *,
    model_name: str,
    metric: str = "balanced_accuracy",
    k_features: int = 15,
    n_perm: int = 1000,
    random_state: int = 67890,
) -> dict:
    """Label-permutation null for a model's metric.

    Because within-patient labels are heterogeneous (most subjects carry >1 cluster),
    a strict per-patient single-label permutation is ill-defined; we permute the
    observation labels while re-deriving folds by subject group, which tests the
    same null (MRI features carry no information about cluster labels) and preserves
    the LOPO structure. The observed (unpermuted) value is included in the null.
    """
    rng = np.random.default_rng(random_state)
    observed = run_region_model(X, y, groups, model_name=model_name, region="perm",
                               k_features=k_features, random_state=random_state).obs_metrics[metric]
    null = []
    for _ in range(n_perm):
        yp = rng.permutation(y)
        res = run_region_model(X, yp, groups, model_name=model_name, region="perm",
                              k_features=k_features, random_state=random_state)
        v = res.obs_metrics.get(metric)
        if v is not None:
            null.append(v)
    null = np.array(null)
    p = (np.sum(null >= observed) + 1) / (len(null) + 1)
    return {
        "metric": metric, "model": model_name, "observed": float(observed),
        "n_perm": int(len(null)), "perm_p_value": float(p),
        "null_mean": float(np.mean(null)), "null_p95": float(np.percentile(null, 95)),
    }

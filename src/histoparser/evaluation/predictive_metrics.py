"""Multiclass predictive metrics with honest handling of undefined cases.

Where a metric is undefined (e.g. AUROC when a class has no test support), we
return ``None`` with the reason rather than a misleading ``0``.
"""
from __future__ import annotations

import numpy as np
from sklearn.metrics import (
    accuracy_score,
    balanced_accuracy_score,
    cohen_kappa_score,
    confusion_matrix,
    f1_score,
    matthews_corrcoef,
    precision_score,
    recall_score,
    roc_auc_score,
)


def compute_metrics(
    y_true: np.ndarray,
    y_pred: np.ndarray,
    proba: np.ndarray | None,
    classes: list,
) -> dict:
    """Compute the full metric bundle for out-of-fold predictions."""
    y_true = np.asarray(y_true)
    y_pred = np.asarray(y_pred)
    out: dict = {
        "n": int(len(y_true)),
        "accuracy": float(accuracy_score(y_true, y_pred)),
        "balanced_accuracy": float(balanced_accuracy_score(y_true, y_pred)),
        "macro_f1": float(f1_score(y_true, y_pred, average="macro", zero_division=0)),
        "weighted_f1": float(f1_score(y_true, y_pred, average="weighted", zero_division=0)),
        "macro_precision": float(precision_score(y_true, y_pred, average="macro", zero_division=0)),
        "macro_recall": float(recall_score(y_true, y_pred, average="macro", zero_division=0)),
        "mcc": float(matthews_corrcoef(y_true, y_pred)) if len(np.unique(y_true)) > 1 else None,
        "cohen_kappa": float(cohen_kappa_score(y_true, y_pred)),
        "confusion_matrix": confusion_matrix(y_true, y_pred, labels=classes).tolist(),
        "classes": list(classes),
    }
    out["auroc_ovr_macro"], out["auroc_note"] = _safe_auroc(y_true, proba, classes)
    return out


def _safe_auroc(y_true: np.ndarray, proba: np.ndarray | None, classes: list):
    if proba is None:
        return None, "no probability estimates available"
    present = np.unique(y_true)
    if len(present) < 2:
        return None, "AUROC undefined: <2 classes present in evaluation set"
    # Restrict to classes present; renormalize probabilities over them.
    idx = [i for i, c in enumerate(classes) if c in present]
    if len(idx) < 2:
        return None, "AUROC undefined: <2 scored classes present"
    sub = proba[:, idx]
    row = sub.sum(axis=1, keepdims=True)
    row[row == 0] = 1.0
    sub = sub / row
    try:
        auc = roc_auc_score(y_true, sub, multi_class="ovr", average="macro",
                            labels=[classes[i] for i in idx])
        return float(auc), "ovr macro over classes present in test set"
    except ValueError as e:
        return None, f"AUROC undefined: {e}"

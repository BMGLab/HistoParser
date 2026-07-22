"""Internal clustering quality and agreement metrics."""
from __future__ import annotations

import numpy as np
from sklearn.metrics import (
    adjusted_mutual_info_score,
    adjusted_rand_score,
    calinski_harabasz_score,
    davies_bouldin_score,
    normalized_mutual_info_score,
    silhouette_score,
)
from sklearn.preprocessing import StandardScaler


def internal_indices(X: np.ndarray, labels: np.ndarray) -> dict:
    """Silhouette, Calinski-Harabasz, Davies-Bouldin (NaN when undefined)."""
    Xs = StandardScaler().fit_transform(np.nan_to_num(X))
    uniq = np.unique(labels)
    if len(uniq) < 2 or len(uniq) >= len(labels):
        return {"silhouette": None, "calinski_harabasz": None, "davies_bouldin": None,
                "note": "undefined: <2 or degenerate clusters"}
    return {
        "silhouette": float(silhouette_score(Xs, labels)),
        "calinski_harabasz": float(calinski_harabasz_score(Xs, labels)),
        "davies_bouldin": float(davies_bouldin_score(Xs, labels)),
    }


def agreement(labels_a: np.ndarray, labels_b: np.ndarray) -> dict:
    """ARI / AMI / NMI / variation-of-information between two labellings."""
    return {
        "adjusted_rand": float(adjusted_rand_score(labels_a, labels_b)),
        "adjusted_mutual_info": float(adjusted_mutual_info_score(labels_a, labels_b)),
        "normalized_mutual_info": float(normalized_mutual_info_score(labels_a, labels_b)),
        "variation_of_information": _variation_of_information(labels_a, labels_b),
    }


def _variation_of_information(a: np.ndarray, b: np.ndarray) -> float:
    """VI(a,b) = H(a|b) + H(b|a) in bits."""
    a = np.asarray(a); b = np.asarray(b)
    def entropy_cond(x, y):
        h = 0.0
        for yv in np.unique(y):
            idx = y == yv
            py = idx.mean()
            sub = x[idx]
            for xv in np.unique(sub):
                pxy = (sub == xv).mean()
                if pxy > 0:
                    h -= py * pxy * np.log2(pxy)
        return h
    return float(entropy_cond(a, b) + entropy_cond(b, a))


def cluster_size_distribution(labels: np.ndarray, *, min_frac_warn: float = 0.05) -> dict:
    uniq, counts = np.unique(labels, return_counts=True)
    n = len(labels)
    sizes = {int(u): int(c) for u, c in zip(uniq, counts)}
    small = [int(u) for u, c in zip(uniq, counts) if c / n < min_frac_warn]
    return {"sizes": sizes, "n": n, "small_clusters": small,
            "min_fraction": float(counts.min() / n)}

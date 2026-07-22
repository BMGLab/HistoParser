"""Ward hierarchical clustering with prespecified, stability-based k selection.

Provides:
* :func:`ward_labels_legacy` - the legacy 0.39*max-distance cut (reproduction).
* :func:`ward_labels_k` - a clean cut into exactly ``k`` clusters.
* :func:`select_k` - stability + internal-index driven choice over a k range,
  following the preregistered decision rule.
"""
from __future__ import annotations

import dataclasses

import numpy as np
from scipy.cluster.hierarchy import fcluster, linkage
from sklearn.preprocessing import StandardScaler


def _scaled(X: np.ndarray) -> np.ndarray:
    return StandardScaler().fit_transform(np.nan_to_num(X))


def ward_linkage(X: np.ndarray, *, standardize: bool = True) -> np.ndarray:
    Xs = _scaled(X) if standardize else np.nan_to_num(X)
    return linkage(Xs, method="ward")


def ward_labels_legacy(X: np.ndarray, *, fraction: float = 0.39, standardize: bool = True) -> np.ndarray:
    """Reproduce the legacy cut at ``fraction * max linkage distance``."""
    Z = ward_linkage(X, standardize=standardize)
    threshold = fraction * float(np.max(Z[:, 2]))
    return fcluster(Z, threshold, criterion="distance")


def ward_labels_k(X: np.ndarray, k: int, *, standardize: bool = True) -> np.ndarray:
    """Cut the Ward tree into exactly ``k`` clusters."""
    Z = ward_linkage(X, standardize=standardize)
    return fcluster(Z, k, criterion="maxclust")


@dataclasses.dataclass
class KSelection:
    k_range: list[int]
    silhouette: dict[int, float]
    calinski_harabasz: dict[int, float]
    davies_bouldin: dict[int, float]
    consensus_ari: dict[int, float]
    min_cluster_fraction: dict[int, float]
    chosen_k: int
    decision_rule: str

    def to_dict(self) -> dict:
        return {
            "k_range": self.k_range,
            "silhouette": self.silhouette,
            "calinski_harabasz": self.calinski_harabasz,
            "davies_bouldin": self.davies_bouldin,
            "consensus_ari": self.consensus_ari,
            "min_cluster_fraction": self.min_cluster_fraction,
            "chosen_k": self.chosen_k,
            "decision_rule": self.decision_rule,
        }


def select_k(
    X: np.ndarray,
    *,
    k_range: tuple[int, ...] = (2, 3, 4, 5, 6, 7, 8),
    n_bootstrap: int = 100,
    min_cluster_frac: float = 0.05,
    silhouette_tol: float = 0.02,
    random_state: int = 20240722,
    standardize: bool = True,
) -> KSelection:
    """Choose k per the preregistered rule.

    Rule: choose the k maximizing mean bootstrap-consensus ARI subject to
    silhouette within ``silhouette_tol`` of its max and no cluster smaller than
    ``min_cluster_frac``; ties broken by higher Calinski-Harabasz.
    """
    from sklearn.metrics import (
        calinski_harabasz_score,
        davies_bouldin_score,
        silhouette_score,
    )

    Xs = _scaled(X) if standardize else np.nan_to_num(X)
    n = Xs.shape[0]
    rng = np.random.default_rng(random_state)

    sil, ch, db, cons, minfrac = {}, {}, {}, {}, {}
    for k in k_range:
        labels = ward_labels_k(Xs, k, standardize=False)
        uniq, counts = np.unique(labels, return_counts=True)
        minfrac[k] = float(counts.min() / n)
        if len(uniq) < 2 or len(uniq) >= n:
            sil[k] = float("nan"); ch[k] = float("nan"); db[k] = float("nan")
        else:
            sil[k] = float(silhouette_score(Xs, labels))
            ch[k] = float(calinski_harabasz_score(Xs, labels))
            db[k] = float(davies_bouldin_score(Xs, labels))
        cons[k] = _bootstrap_consensus_ari(Xs, k, n_bootstrap, rng)

    chosen = _apply_decision_rule(k_range, sil, ch, cons, minfrac, min_cluster_frac, silhouette_tol)
    rule = (
        f"argmax consensus_ARI s.t. silhouette>=max_silhouette-{silhouette_tol} "
        f"and min_cluster_fraction>={min_cluster_frac}; ties -> higher CH"
    )
    return KSelection(list(k_range), sil, ch, db, cons, minfrac, chosen, rule)


def _apply_decision_rule(k_range, sil, ch, cons, minfrac, min_cluster_frac, silhouette_tol) -> int:
    valid_sils = [sil[k] for k in k_range if np.isfinite(sil[k])]
    max_sil = max(valid_sils) if valid_sils else float("nan")
    candidates = [
        k for k in k_range
        if minfrac[k] >= min_cluster_frac
        and np.isfinite(sil[k]) and sil[k] >= max_sil - silhouette_tol
    ]
    if not candidates:  # relax the size constraint if nothing qualifies
        candidates = [k for k in k_range if np.isfinite(sil[k])]
    if not candidates:
        return k_range[0]
    # maximize consensus ARI, break ties by CH
    return max(candidates, key=lambda k: (cons.get(k, 0.0), ch.get(k, 0.0)))


def _bootstrap_consensus_ari(Xs: np.ndarray, k: int, n_bootstrap: int, rng: np.random.Generator,
                             max_pairs: int = 3000) -> float:
    """Mean pairwise ARI between clusterings on bootstrap resamples (stability).

    The number of clusterings scales with ``n_bootstrap``; the pairwise comparison
    is capped at ``max_pairs`` randomly sampled pairs so the cost stays linear in
    ``n_bootstrap`` rather than quadratic (the estimate is unbiased).
    """
    from sklearn.metrics import adjusted_rand_score

    n = Xs.shape[0]
    label_sets = []
    for _ in range(n_bootstrap):
        idx = rng.choice(n, size=n, replace=True)
        uniq = np.unique(idx)
        if len(uniq) <= k:
            continue
        sub = Xs[uniq]
        labels = ward_labels_k(sub, k, standardize=False)
        full = np.full(n, -1)
        full[uniq] = labels
        label_sets.append(full)
    m = len(label_sets)
    if m < 2:
        return float("nan")
    all_pairs = [(i, j) for i in range(m) for j in range(i + 1, m)]
    if len(all_pairs) > max_pairs:
        sel = rng.choice(len(all_pairs), size=max_pairs, replace=False)
        all_pairs = [all_pairs[s] for s in sel]
    aris = []
    for i, j in all_pairs:
        a, b = label_sets[i], label_sets[j]
        mask = (a >= 0) & (b >= 0)
        if mask.sum() > k:
            aris.append(adjusted_rand_score(a[mask], b[mask]))
    return float(np.mean(aris)) if aris else float("nan")


def merge_clusters(labels: np.ndarray, groups: list[list[int]]) -> np.ndarray:
    """Merge label groups (e.g., clusters 1 and 4) into single labels.

    ``groups`` is a list of label-lists to merge; the first label in each group is
    the surviving label. Used for the labelled 3-class sensitivity analysis.
    """
    out = labels.copy()
    for grp in groups:
        target = grp[0]
        for lab in grp[1:]:
            out[out == lab] = target
    # Relabel to contiguous 1..K
    uniq = {v: i + 1 for i, v in enumerate(sorted(np.unique(out)))}
    return np.array([uniq[v] for v in out])

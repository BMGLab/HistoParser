"""Clustering stability & membership uncertainty.

Bootstrap consensus matrix, per-sample membership confidence/entropy, and
cluster-wise Jaccard stability across resamples.
"""
from __future__ import annotations

import numpy as np

from .clustering import ward_labels_k


def consensus_matrix(
    X: np.ndarray,
    k: int,
    *,
    n_bootstrap: int = 200,
    random_state: int = 12345,
) -> tuple[np.ndarray, np.ndarray]:
    """Return (consensus, co-sampling) matrices from bootstrap Ward clusterings.

    ``consensus[i,j]`` = fraction of bootstraps (in which both i and j were sampled)
    where i and j fell in the same cluster.
    """
    from sklearn.preprocessing import StandardScaler

    Xs = StandardScaler().fit_transform(np.nan_to_num(X))
    n = Xs.shape[0]
    rng = np.random.default_rng(random_state)
    co_cluster = np.zeros((n, n))
    co_sample = np.zeros((n, n))
    for _ in range(n_bootstrap):
        idx = np.unique(rng.choice(n, size=n, replace=True))
        if len(idx) <= k:
            continue
        labels = ward_labels_k(Xs[idx], k, standardize=False)
        for a in range(len(idx)):
            ia = idx[a]
            co_sample[ia, idx] += 1
            same = idx[labels == labels[a]]
            co_cluster[ia, same] += 1
    with np.errstate(invalid="ignore", divide="ignore"):
        consensus = np.where(co_sample > 0, co_cluster / co_sample, 0.0)
    return consensus, co_sample


def membership_confidence(
    X: np.ndarray,
    k: int,
    *,
    n_bootstrap: int = 200,
    random_state: int = 12345,
) -> dict[str, np.ndarray]:
    """Per-sample assignment probabilities, top-confidence, and entropy.

    Aligns each bootstrap clustering to a reference labelling via the Hungarian
    algorithm so cluster indices are comparable, then tallies assignment frequency.
    """
    from scipy.optimize import linear_sum_assignment
    from sklearn.preprocessing import StandardScaler

    Xs = StandardScaler().fit_transform(np.nan_to_num(X))
    n = Xs.shape[0]
    ref = ward_labels_k(Xs, k, standardize=False)
    ref_ids = sorted(np.unique(ref))
    rng = np.random.default_rng(random_state)

    counts = np.zeros((n, k))
    sampled = np.zeros(n)
    for _ in range(n_bootstrap):
        idx = np.unique(rng.choice(n, size=n, replace=True))
        if len(idx) <= k:
            continue
        labels = ward_labels_k(Xs[idx], k, standardize=False)
        mapping = _align_labels(ref[idx], labels, ref_ids, linear_sum_assignment)
        for pos, i in enumerate(idx):
            aligned = mapping.get(labels[pos], labels[pos])
            ci = ref_ids.index(aligned) if aligned in ref_ids else (aligned - 1) % k
            counts[i, ci] += 1
            sampled[i] += 1
    with np.errstate(invalid="ignore", divide="ignore"):
        probs = np.where(sampled[:, None] > 0, counts / sampled[:, None], 0.0)
    top_conf = probs.max(axis=1)
    entropy = -np.nansum(np.where(probs > 0, probs * np.log2(probs), 0.0), axis=1)
    return {"probs": probs, "confidence": top_conf, "entropy": entropy, "reference_labels": ref}


def _align_labels(ref_sub, new_sub, ref_ids, lsa) -> dict[int, int]:
    new_ids = sorted(np.unique(new_sub))
    cost = np.zeros((len(new_ids), len(ref_ids)))
    for a, nl in enumerate(new_ids):
        for b, rl in enumerate(ref_ids):
            cost[a, b] = -np.sum((new_sub == nl) & (ref_sub == rl))
    row, col = lsa(cost)
    return {new_ids[r]: ref_ids[c] for r, c in zip(row, col)}


def jaccard_cluster_stability(
    X: np.ndarray,
    k: int,
    *,
    n_bootstrap: int = 200,
    random_state: int = 12345,
) -> dict[int, float]:
    """Mean maximum-Jaccard stability per reference cluster across bootstraps."""
    from sklearn.preprocessing import StandardScaler

    Xs = StandardScaler().fit_transform(np.nan_to_num(X))
    n = Xs.shape[0]
    ref = ward_labels_k(Xs, k, standardize=False)
    ref_ids = sorted(np.unique(ref))
    ref_sets = {c: set(np.where(ref == c)[0]) for c in ref_ids}
    rng = np.random.default_rng(random_state)

    per_cluster: dict[int, list[float]] = {c: [] for c in ref_ids}
    for _ in range(n_bootstrap):
        idx = np.unique(rng.choice(n, size=n, replace=True))
        if len(idx) <= k:
            continue
        labels = ward_labels_k(Xs[idx], k, standardize=False)
        boot_sets = [set(idx[labels == bl]) for bl in np.unique(labels)]
        for c in ref_ids:
            rs = ref_sets[c]
            best = 0.0
            for bs in boot_sets:
                union = rs | bs
                if union:
                    best = max(best, len(rs & bs) / len(union))
            per_cluster[c].append(best)
    return {c: float(np.mean(v)) if v else float("nan") for c, v in per_cluster.items()}

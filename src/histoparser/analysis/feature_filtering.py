"""Cluster-independent feature preprocessing for the hardened primary analysis.

Replaces the legacy circular selection (KMeans pseudo-labels -> ANOVA/MI/RF ->
recluster) with filtering that never sees any cluster label:

1. missingness filter (drop features with > ``max_missing`` fraction NaN),
2. near-zero-variance filter,
3. correlation/redundancy control (greedily drop one of each highly-correlated pair).

Every removed feature is recorded with the reason, so nothing is dropped silently.
"""
from __future__ import annotations

import dataclasses

import numpy as np
import pandas as pd


@dataclasses.dataclass
class FilterResult:
    kept: list[str]
    removed: dict[str, str]  # feature -> reason

    def as_records(self) -> list[dict[str, str]]:
        recs = [{"feature": f, "status": "kept", "reason": ""} for f in self.kept]
        recs += [{"feature": f, "status": "removed", "reason": r} for f, r in self.removed.items()]
        return recs


def filter_features(
    df: pd.DataFrame,
    feature_cols: list[str],
    *,
    max_missing: float = 0.2,
    nzv_threshold: float = 1e-8,
    corr_threshold: float = 0.95,
) -> FilterResult:
    r"""Apply missingness, near-zero-variance, and correlation filters.

    Parameters
    ----------
    df:
        Feature matrix (rows = samples).
    feature_cols:
        Candidate feature columns.
    max_missing:
        Drop features whose NaN fraction exceeds this.
    nzv_threshold:
        Drop features whose variance is below this (after standardization the
        threshold is on raw variance; constant columns are always removed).
    corr_threshold:
        For each pair with \|Spearman r\| >= this, drop the later feature.
    """
    removed: dict[str, str] = {}
    X = df[feature_cols]

    # 1. Missingness
    miss = X.isna().mean()
    for f in feature_cols:
        if miss[f] > max_missing:
            removed[f] = f"missing_fraction={miss[f]:.3f}>{max_missing}"
    cols = [f for f in feature_cols if f not in removed]

    # 2. Near-zero variance (on available values)
    var = X[cols].var(numeric_only=True)
    for f in cols:
        v = var.get(f, np.nan)
        if not np.isfinite(v) or v < nzv_threshold:
            removed[f] = f"near_zero_variance(var={v:.3g})"
    cols = [f for f in cols if f not in removed]

    # 3. Correlation/redundancy (Spearman, robust to monotone scaling)
    if len(cols) > 1:
        corr = X[cols].corr(method="spearman").abs()
        upper = corr.where(np.triu(np.ones(corr.shape, dtype=bool), k=1))
        for f in cols:
            if f in removed:
                continue
            partners = upper.index[(upper[f] >= corr_threshold).fillna(False)].tolist()
            for p in partners:
                if p not in removed and p != f:
                    removed[p] = f"corr_redundant_with={f}(|rho|>={corr_threshold})"
    kept = [f for f in feature_cols if f not in removed]
    return FilterResult(kept=kept, removed=removed)


def legacy_circular_selection(
    df: pd.DataFrame,
    feature_cols: list[str],
    *,
    n_kmeans_clusters: int = 3,
    k_best: int = 20,
    random_state: int = 42,
) -> dict[str, object]:
    """Reproduce the legacy circular selection to *quantify* its optimism.

    KMeans pseudo-labels on the full matrix -> union of top-``k_best`` features by
    ANOVA F, mutual information, and Random-Forest importance. Returned for
    comparison/audit only; **not** used as evidence of cluster validity.
    """
    from sklearn.cluster import KMeans
    from sklearn.ensemble import RandomForestClassifier
    from sklearn.feature_selection import SelectKBest, f_classif, mutual_info_classif
    from sklearn.preprocessing import StandardScaler

    X = df[feature_cols].to_numpy(dtype=float)
    X = StandardScaler().fit_transform(np.nan_to_num(X))
    labels = KMeans(n_clusters=n_kmeans_clusters, random_state=random_state, n_init=10).fit_predict(X)

    f_sel = SelectKBest(f_classif, k=min(k_best, len(feature_cols))).fit(X, labels)
    mi_sel = SelectKBest(mutual_info_classif, k=min(k_best, len(feature_cols))).fit(X, labels)
    rf = RandomForestClassifier(n_estimators=100, random_state=random_state).fit(X, labels)

    cols = np.array(feature_cols)
    top_f = set(cols[np.argsort(f_sel.scores_)[::-1][:k_best]])
    top_mi = set(cols[np.argsort(mi_sel.scores_)[::-1][:k_best]])
    top_rf = set(cols[np.argsort(rf.feature_importances_)[::-1][:k_best]])
    union = sorted(top_f | top_mi | top_rf)
    return {
        "n_kmeans_clusters": n_kmeans_clusters,
        "k_best": k_best,
        "n_selected_union": len(union),
        "selected": union,
        "overlap_all_three": len(top_f & top_mi & top_rf),
    }

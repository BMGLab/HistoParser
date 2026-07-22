"""Patient-aware association testing between morphology clusters and clinical/genomic
variables.

Design choices (per preregistration and scientific rules):
* Unit of analysis is the *patient*: slides are aggregated to a patient-level value
  before testing, so correlated slides are never counted as independent.
* Sparse R x C tables use Fisher's exact test (2x2) or a Monte-Carlo permutation
  exact test on the chi-square statistic (general R x C / Freeman-Halton spirit).
* Effect sizes (Cramer's V, odds ratio for 2x2) with bootstrap CIs are reported.
* The full family is BH-FDR corrected; ALL tested variables are returned, not only
  the significant ones. Negative controls are supported.
"""
from __future__ import annotations

import dataclasses

import numpy as np
import pandas as pd
from scipy import stats

NA_TOKENS = {"Not Available", "Not Performed", "No alteration", "nan", "NaN", ""}


@dataclasses.dataclass
class AssociationResult:
    variable: str
    n_patients: int
    table_shape: tuple[int, int]
    test: str
    raw_p: float
    cramers_v: float
    cramers_v_ci: tuple[float, float]
    odds_ratio: float | None
    min_expected: float
    hypothesis: str  # 'prespecified' | 'exploratory' | 'negative_control'
    note: str = ""


def _aggregate_to_patient(
    df: pd.DataFrame, cluster_col: str, var: str, group: pd.Series
) -> pd.DataFrame:
    """One row per patient: majority cluster and majority non-NA value of ``var``."""
    work = pd.DataFrame({
        "group": group.values,
        "cluster": df[cluster_col].values,
        "var": df[var].astype("string").values,
    })
    work["var"] = work["var"].where(~work["var"].isin(NA_TOKENS), other=pd.NA)

    def majority(s: pd.Series):
        s = s.dropna()
        if s.empty:
            return pd.NA
        return s.value_counts().idxmax()

    agg = work.groupby("group").agg(cluster=("cluster", majority), var=("var", majority))
    agg = agg.dropna(subset=["cluster", "var"])
    return agg


def cramers_v(table: np.ndarray) -> float:
    """Bias-corrected Cramer's V for an R x C contingency table."""
    chi2 = stats.chi2_contingency(table, correction=False)[0]
    n = table.sum()
    if n == 0:
        return float("nan")
    r, c = table.shape
    phi2 = chi2 / n
    phi2corr = max(0.0, phi2 - (c - 1) * (r - 1) / (n - 1))
    rcorr = r - (r - 1) ** 2 / (n - 1)
    ccorr = c - (c - 1) ** 2 / (n - 1)
    denom = min(rcorr - 1, ccorr - 1)
    if denom <= 0:
        return float("nan")
    return float(np.sqrt(phi2corr / denom))


def _chi2_stat(table: np.ndarray, expected: np.ndarray) -> float:
    """Pearson chi-square statistic with a fixed expected table (fast, no scipy)."""
    with np.errstate(divide="ignore", invalid="ignore"):
        contrib = np.where(expected > 0, (table - expected) ** 2 / expected, 0.0)
    return float(contrib.sum())


def monte_carlo_pvalue(table: np.ndarray, *, n_resamples: int = 10000, seed: int = 12345) -> float:
    """Monte-Carlo permutation p-value on the chi-square statistic for R x C tables.

    Conditions on BOTH margins: the row assignment and the multiset of column labels
    are fixed, and only their pairing is permuted (Freeman-Halton spirit). Vectorised
    with ``np.bincount`` and a constant expected table for speed.
    """
    rng = np.random.default_rng(seed)
    row_marg = table.sum(axis=1)
    col_marg = table.sum(axis=0)
    n = int(table.sum())
    r, c = table.shape
    if n == 0 or (row_marg > 0).sum() < 2 or (col_marg > 0).sum() < 2:
        return float("nan")
    expected = np.outer(row_marg, col_marg) / n
    observed = _chi2_stat(table, expected)
    rows = np.repeat(np.arange(r), row_marg)
    cols = np.repeat(np.arange(c), col_marg)
    count = 0
    for _ in range(n_resamples):
        permuted = rng.permutation(cols)
        flat = np.bincount(rows * c + permuted, minlength=r * c)
        stat = _chi2_stat(flat.reshape(r, c), expected)
        if stat >= observed - 1e-9:
            count += 1
    return (count + 1) / (n_resamples + 1)


def _bootstrap_cramers_v_ci(
    clusters: np.ndarray, values: np.ndarray, *, n_boot: int = 2000, seed: int = 12345
) -> tuple[float, float]:
    rng = np.random.default_rng(seed)
    n = len(clusters)
    vals = []
    for _ in range(n_boot):
        idx = rng.choice(n, size=n, replace=True)
        ct = pd.crosstab(pd.Series(clusters[idx]), pd.Series(values[idx])).to_numpy()
        if ct.shape[0] < 2 or ct.shape[1] < 2:
            continue
        v = cramers_v(ct)
        if np.isfinite(v):
            vals.append(v)
    if len(vals) < 10:
        return (float("nan"), float("nan"))
    return (float(np.percentile(vals, 2.5)), float(np.percentile(vals, 97.5)))


def test_variable(
    df: pd.DataFrame,
    var: str,
    group: pd.Series,
    *,
    cluster_col: str = "Cluster",
    hypothesis: str = "exploratory",
    n_boot: int = 2000,
    n_mc: int = 10000,
    seed: int = 12345,
) -> AssociationResult | None:
    """Test one variable's association with cluster at patient level."""
    agg = _aggregate_to_patient(df, cluster_col, var, group)
    if len(agg) < 3 or agg["var"].nunique() < 2 or agg["cluster"].nunique() < 2:
        return AssociationResult(
            variable=var, n_patients=len(agg), table_shape=(agg["cluster"].nunique(), agg["var"].nunique()),
            test="skipped", raw_p=float("nan"), cramers_v=float("nan"),
            cramers_v_ci=(float("nan"), float("nan")), odds_ratio=None, min_expected=float("nan"),
            hypothesis=hypothesis, note="insufficient variation at patient level",
        )
    ct = pd.crosstab(agg["cluster"], agg["var"])
    table = ct.to_numpy()
    expected = stats.chi2_contingency(table, correction=False)[3]
    min_exp = float(expected.min())

    if table.shape == (2, 2):
        odds, p = stats.fisher_exact(table)
        test = "fisher_exact_2x2"
        odds_ratio = float(odds)
    else:
        p = monte_carlo_pvalue(table, n_resamples=n_mc, seed=seed)
        test = "monte_carlo_exact_RxC"
        odds_ratio = None

    v = cramers_v(table)
    ci = _bootstrap_cramers_v_ci(agg["cluster"].to_numpy(), agg["var"].to_numpy(),
                                 n_boot=n_boot, seed=seed)
    return AssociationResult(
        variable=var, n_patients=len(agg), table_shape=table.shape, test=test,
        raw_p=float(p), cramers_v=float(v), cramers_v_ci=ci, odds_ratio=odds_ratio,
        min_expected=min_exp, hypothesis=hypothesis,
    )


def bh_fdr(pvalues: list[float]) -> list[float]:
    """Benjamini-Hochberg FDR q-values (NaNs preserved, excluded from ranking)."""
    p = np.asarray(pvalues, dtype=float)
    finite = np.isfinite(p)
    q = np.full_like(p, np.nan)
    idx = np.where(finite)[0]
    if len(idx) == 0:
        return q.tolist()
    pv = p[idx]
    order = np.argsort(pv)
    ranked = pv[order]
    m = len(pv)
    q_ranked = ranked * m / (np.arange(m) + 1)
    q_ranked = np.minimum.accumulate(q_ranked[::-1])[::-1]
    q_sorted = np.clip(q_ranked, 0, 1)
    q_vals = np.empty(m)
    q_vals[order] = q_sorted
    q[idx] = q_vals
    return q.tolist()


def run_association_family(
    df: pd.DataFrame,
    variables: list[str],
    group: pd.Series,
    *,
    cluster_col: str = "Cluster",
    prespecified: tuple[str, ...] = (),
    negative_controls: tuple[str, ...] = (),
    n_boot: int = 2000,
    n_mc: int = 10000,
    seed: int = 12345,
) -> pd.DataFrame:
    """Test a family of variables, apply BH-FDR, return a complete tidy table."""
    results: list[AssociationResult] = []
    for var in variables:
        if var not in df.columns:
            continue
        hyp = ("prespecified" if var in prespecified
               else "negative_control" if var in negative_controls
               else "exploratory")
        res = test_variable(df, var, group, cluster_col=cluster_col, hypothesis=hyp,
                            n_boot=n_boot, n_mc=n_mc, seed=seed)
        if res is not None:
            results.append(res)
    rows = [dataclasses.asdict(r) for r in results]
    out = pd.DataFrame(rows)
    if not out.empty:
        out["bh_q"] = bh_fdr(out["raw_p"].tolist())
        out["significant_raw"] = out["raw_p"] < 0.05
        out["significant_fdr"] = out["bh_q"] < 0.05
        out = out.sort_values("raw_p", na_position="last").reset_index(drop=True)
    return out

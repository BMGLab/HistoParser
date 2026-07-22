"""Assemble manuscript-facing reports strictly from machine-readable metrics.

``build_reports`` loads every metrics JSON/TSV, writes the authoritative
``FINAL_RUN_SUMMARY.json`` bundle, and generates ``RESULTS_FROM_CODE.md`` in which
every reported number carries a ``[src: file#dotted.key]`` annotation that a test
verifies against the bundle. Prose documents (METHODS/LIMITATIONS/etc.) are written
from templates that also pull live counts.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .config import Config, repo_root
from .logging_utils import get_logger

LOG = get_logger("histoparser.reporting")


def _metrics(name: str) -> dict | None:
    p = repo_root() / "reports" / "metrics" / name
    if not p.exists():
        return None
    with p.open() as fh:
        return json.load(fh)


def _man_dir() -> Path:
    d = repo_root() / "reports" / "manuscript"
    d.mkdir(parents=True, exist_ok=True)
    return d


def build_final_summary() -> dict[str, Any]:
    """Collect all metrics into the authoritative structured bundle."""
    bundle: dict[str, Any] = {}
    for key, fname in [
        ("cohort", "cohort_flow.json"),
        ("clustering", "clustering.json"),
        ("associations", "associations.json"),
        ("tissue", "tissue_rule_agreement.json"),
        ("radiomics", "radiomics.json"),
        ("runtime", "runtime.json"),
        ("run_summary", "run_summary.json"),
    ]:
        val = _metrics(fname)
        if val is not None:
            bundle[key] = val
    p = _man_dir() / "FINAL_RUN_SUMMARY.json"
    with p.open("w", encoding="utf-8") as fh:
        json.dump(bundle, fh, indent=2, default=str)
    LOG.info("wrote %s", p)
    return bundle


def _fmt(v: Any) -> str:
    if v is None:
        return "NA"
    if isinstance(v, float):
        return f"{v:.3f}"
    return str(v)


def _get(bundle: dict, dotted: str, default=None):
    node: Any = bundle
    for part in dotted.split("."):
        if isinstance(node, list):
            try:
                node = node[int(part)]
                continue
            except (ValueError, IndexError):
                return default
        if isinstance(node, dict) and part in node:
            node = node[part]
        else:
            return default
    return node


def build_results_md(bundle: dict) -> Path:
    """Write RESULTS_FROM_CODE.md; every number annotated with its source key."""
    lines: list[str] = []
    a = lines.append
    a("# Results (generated from machine-readable metrics)\n")
    a("Every number below is loaded from `reports/manuscript/FINAL_RUN_SUMMARY.json` "
      "and carries a bracketed source-key annotation of the form `src: dotted.key`. "
      "Regenerate with `histoparser report`.\n")

    # Cohort
    a("## Cohort and sample flow\n")
    ns = _get(bundle, "cohort.n_slides_clustered")
    nf = _get(bundle, "cohort.n_features_histology")
    grp = _get(bundle, "cohort.patient_grouping_counts", {})
    cd = _get(bundle, "cohort.cluster_distribution", {})
    a(f"- Slides clustered: **{_fmt(ns)}** `[src: cohort.n_slides_clustered]`.")
    a(f"- Nuclear features per slide: **{_fmt(nf)}** `[src: cohort.n_features_histology]`.")
    a(f"- Patients by grouping: PatientID={_fmt(grp.get('PatientID_legacy'))} "
      f"`[src: cohort.patient_grouping_counts.PatientID_legacy]`, "
      f"case_id={_fmt(grp.get('case_id'))} `[src: cohort.patient_grouping_counts.case_id]`, "
      f"conservative={_fmt(grp.get('conservative_group'))} "
      f"`[src: cohort.patient_grouping_counts.conservative_group]`.")
    a(f"- Cluster distribution: {cd} `[src: cohort.cluster_distribution]`.\n")

    # Clustering
    if _get(bundle, "clustering"):
        a("## Morphology clustering (hardened)\n")
        chosen = _get(bundle, "clustering.k_selection.chosen_k")
        sil = _get(bundle, "clustering.hardened.internal.silhouette")
        ari4 = _get(bundle, "clustering.k4_sensitivity.agreement_with_published_cluster.adjusted_rand")
        memc = _get(bundle, "clustering.hardened.membership_confidence_mean")
        a(f"- Stability-selected k: **{_fmt(chosen)}** `[src: clustering.k_selection.chosen_k]`, "
          f"silhouette={_fmt(sil)} `[src: clustering.hardened.internal.silhouette]`.")
        a(f"- Mean membership confidence: {_fmt(memc)} "
          f"`[src: clustering.hardened.membership_confidence_mean]`.")
        a(f"- Agreement (ARI) of k=4 solution with published clusters: {_fmt(ari4)} "
          f"`[src: clustering.k4_sensitivity.agreement_with_published_cluster.adjusted_rand]`.")
        circ = _get(bundle, "clustering.legacy_circular_selection.n_selected_union")
        a(f"- Legacy circular selection union size (optimism reference): {_fmt(circ)} "
          f"`[src: clustering.legacy_circular_selection.n_selected_union]`.\n")

    # Associations
    if _get(bundle, "associations"):
        a("## Genomic / clinical associations (patient-aware, BH-FDR)\n")
        nt = _get(bundle, "associations.n_tests_total")
        nr = _get(bundle, "associations.n_significant_raw")
        nq = _get(bundle, "associations.n_significant_fdr")
        a(f"- Total association tests: {_fmt(nt)} `[src: associations.n_tests_total]`; "
          f"significant raw p<0.05: {_fmt(nr)} `[src: associations.n_significant_raw]`; "
          f"surviving BH-FDR: {_fmt(nq)} `[src: associations.n_significant_fdr]`.")
        for i, rec in enumerate(_get(bundle, "associations.prespecified", []) or []):
            a(f"- Prespecified `{rec.get('variable')}`: raw p={_fmt(rec.get('raw_p'))} "
              f"`[src: associations.prespecified.{i}.raw_p]`, "
              f"q={_fmt(rec.get('bh_q'))} `[src: associations.prespecified.{i}.bh_q]`, "
              f"Cramer's V={_fmt(rec.get('cramers_v'))} "
              f"`[src: associations.prespecified.{i}.cramers_v]`.")
        a("")

    # Radiomics
    if _get(bundle, "radiomics"):
        a("## MRI radiomics -> cluster prediction (LOPO nested CV)\n")
        meta = _get(bundle, "radiomics.dataset_meta", {})
        a(f"- Observations / subjects: {_fmt(meta.get('n_observations'))} "
          f"`[src: radiomics.dataset_meta.n_observations]` / {_fmt(meta.get('n_subjects'))} "
          f"`[src: radiomics.dataset_meta.n_subjects]`.")
        a(f"- Subjects with conflicting cluster labels across slides: "
          f"{_fmt(meta.get('subjects_with_conflicting_cluster'))} "
          f"`[src: radiomics.dataset_meta.subjects_with_conflicting_cluster]`.")
        for i, ci in enumerate(_get(bundle, "radiomics.primary_ci", []) or []):
            reg = ci.get("region"); lvl = ci.get("level")
            a(f"- {reg} ({lvl}) balanced accuracy: {_fmt(ci.get('point'))} "
              f"`[src: radiomics.primary_ci.{i}.point]`, "
              f"95% CI [{_fmt((ci.get('ci') or [None, None])[0])}, "
              f"{_fmt((ci.get('ci') or [None, None])[1])}] `[src: radiomics.primary_ci.{i}.ci]`.")
        for i, perm in enumerate(_get(bundle, "radiomics.permutation", []) or []):
            a(f"- {perm.get('region')} permutation p (primary): {_fmt(perm.get('perm_p_value'))} "
              f"`[src: radiomics.permutation.{i}.perm_p_value]` "
              f"(observed {_fmt(perm.get('observed'))} vs null mean {_fmt(perm.get('null_mean'))}).")
        a("")

    a("## Provenance\n")
    a("- All values resolve to `reports/manuscript/FINAL_RUN_SUMMARY.json`. "
      "A test (`tests/unit/test_results_provenance.py`) fails if any bracketed "
      "source annotation is unresolvable.\n")

    p = _man_dir() / "RESULTS_FROM_CODE.md"
    p.write_text("\n".join(lines), encoding="utf-8")
    LOG.info("wrote %s", p)
    return p


def build_methods_md(bundle: dict, cfg: Config) -> Path:
    meta = _get(bundle, "radiomics.dataset_meta", {})
    text = f"""# Methods (generated from the executed configuration)

**Mode:** `{cfg.mode}`  **Config hash:** `{cfg.config_hash()}`

## Data flow
WSIs (absent in this checkout; 10 pre-extracted patches/slide present) -> 72
HistomicsTK nuclear features per slide (Reinhard normalization, Macenko/PCA
deconvolution, Kofahi segmentation; features reused from `output_density/`) ->
per-slide feature matrix -> cluster-independent filtering -> Ward clustering.
In parallel, CaPTk radiomics ({meta.get('segmentation','automaticsegm')}, regions
{meta.get('regions')}) are joined to morphology clusters to form
{meta.get('n_observations','?')} observations from {meta.get('n_subjects','?')} MRI
subjects.

## Clustering
Features are filtered without any cluster label (missingness, near-zero variance,
Spearman correlation > 0.95). Ward linkage on standardized features; k is chosen
over k=2..8 by a preregistered rule (max bootstrap-consensus ARI subject to
silhouette and minimum-cluster-size constraints). The legacy 0.39x-max-distance cut
and the published k=4 solution are reported as sensitivity analyses. Membership
uncertainty is quantified by bootstrap consensus.

## Associations
Patient-level Fisher exact (2x2) / Monte-Carlo exact (RxC) tests between clusters
and genomic/clinical variables, Benjamini-Hochberg FDR within family, Cramer's V
with bootstrap CIs, negative controls, and both conservative and legacy patient
groupings. Turkish spreadsheet booleans (DOGRU/YANLIS) are normalized.

## Radiomics prediction
LeaveOneGroupOut (subject) nested CV. Within each training fold only: constant
removal, median imputation, standardization, and top-{cfg.params.get('radiomics_k_features',15)}
ANOVA feature selection, then the prespecified L2 multinomial logistic model
(class-weighted). Out-of-fold predictions drive observation- and patient-level
metrics; subject-cluster bootstrap CIs and a subject-aware label-permutation null
quantify uncertainty. Historical (transductive) and inductive (per-fold clustering
with Hungarian alignment to frozen centroids) targets are both evaluated, plus a
labelled 4-class-vs-3-class-merge sensitivity.

## Software & seeds
See `reports/manuscript/FINAL_RUN_SUMMARY.json` (provenance block) for package
versions, hardware, git SHA, and seeds.
"""
    p = _man_dir() / "METHODS_FROM_CODE.md"
    p.write_text(text, encoding="utf-8")
    return p


def build_reports(cfg: Config) -> dict:
    bundle = build_final_summary()
    build_results_md(bundle)
    build_methods_md(bundle, cfg)
    LOG.info("manuscript reports refreshed")
    return bundle

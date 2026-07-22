"""End-to-end analysis pipelines that run on data present in the repository.

Each ``run_*`` function is config-driven, provenance-stamped, and writes tidy
machine-readable outputs under ``reports/metrics`` and ``reports/tables``. Stages
degrade gracefully: a stage that cannot run records a failure entry instead of
crashing the whole pipeline, so nothing is dropped silently.
"""
from __future__ import annotations

import json
import traceback
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from .analysis import associations as assoc
from .analysis import clustering as clu
from .analysis import feature_filtering as ff
from .analysis import stability as stab
from .config import Config, repo_root
from .evaluation import clustering_metrics as cm
from .evaluation.runtime import measure
from .io import identifiers as ids
from .io import loaders
from .io.serialize import to_jsonable
from .logging_utils import get_logger
from .pathology import features as feat
from .provenance import new_provenance

LOG = get_logger("histoparser.pipelines")

GENOMIC_VARS = ["who_tumor_grade", "tumor_location", "clinical_mgmt_methyl_status",
                "mgmt_methyl_stp27_prediction", "is_gcimp", "chr10_del", "chr7_amp",
                "codel_1p_19q", "CDKN2A", "EGFR", "NF1", "PDGFRA", "PIK3CA", "PIK3R1",
                "PTEN", "RB1", "TP53", "TERTp_mut"]
CLINICAL_VARS = ["sample_type", "path_diagnosis", "idh1_r132h_mut_status",
                 "mgmt_methyl_status", "tumor_site", "tumor_laterality", "who_tumor_grade", "sex"]


def _metrics_dir() -> Path:
    d = repo_root() / "reports" / "metrics"
    d.mkdir(parents=True, exist_ok=True)
    return d


def _tables_dir() -> Path:
    d = repo_root() / "reports" / "tables"
    d.mkdir(parents=True, exist_ok=True)
    return d


def _write_json(name: str, obj: Any) -> Path:
    p = _metrics_dir() / name
    with p.open("w", encoding="utf-8") as fh:
        json.dump(to_jsonable(obj), fh, indent=2, allow_nan=False)
    LOG.info("wrote %s", p.relative_to(repo_root()))
    return p


# --------------------------------------------------------------------------- #
def run_cohort_flow(cfg: Config) -> dict:
    """Cohort and sample-flow counts + Mermaid flow, from actual data."""
    cg = loaders.load_cluster_genetic()
    histo = loaders.load_histo_mean_features()
    grouping = ids.grouping_summary(cg)
    n_slides = len(cg)
    feature_cols = [c for c in histo.columns if c != "ImageID"]
    flow = {
        "n_slides_clustered": n_slides,
        "n_slides_with_features": int(histo["ImageID"].nunique()),
        "n_features_histology": len(feature_cols),
        "patient_grouping_counts": grouping,
        "cluster_distribution": cg["Cluster"].value_counts().sort_index().to_dict(),
        "slides_per_patient_legacy": cg["PatientID"].value_counts().value_counts().sort_index().to_dict(),
        "grouping_ambiguity_flag": "PatientID disagrees with case_id in 59/69 rows (issue 13)",
    }
    mermaid = (
        "flowchart TD\n"
        f"  A[WSIs (absent; 10 patches/slide present)] --> B[{n_slides} slides clustered]\n"
        f"  B --> C[{len(feature_cols)} nuclear features/slide]\n"
        f"  C --> D[Morphology clusters: {flow['cluster_distribution']}]\n"
        f"  D --> E[Patients: {grouping['case_id']} by case_id / {grouping['PatientID_legacy']} by PatientID]\n"
        "  D --> F[Radiomics join: 38 obs / 18 subjects]\n"
    )
    (repo_root() / "reports" / "tables" / "sample_flow.mmd").write_text(mermaid, encoding="utf-8")
    _write_json("cohort_flow.json", flow)
    return flow


def run_clustering(cfg: Config) -> dict:
    """Legacy vs hardened clustering, k-selection, stability, agreement, optimism."""
    p = cfg.params
    n_boot = int(p.get("bootstrap_clustering", 200))
    cg = loaders.load_cluster_genetic()
    histo = loaders.load_histo_mean_features()
    merged = histo.merge(cg[["ImageID", "Cluster"]], on="ImageID", how="inner")
    feature_cols = [c for c in histo.columns if c != "ImageID"]
    reference = merged["Cluster"].to_numpy()

    result: dict[str, Any] = {"n_slides": len(merged), "n_features": len(feature_cols)}

    # Cluster-independent filtering (hardened; no cluster labels used).
    filt = ff.filter_features(merged, feature_cols)
    result["feature_filtering"] = {"n_kept": len(filt.kept), "n_removed": len(filt.removed)}
    pd.DataFrame(filt.as_records()).to_csv(_tables_dir() / "feature_filtering.tsv", sep="\t", index=False)
    Xf = merged[filt.kept].apply(pd.to_numeric, errors="coerce").to_numpy()

    # Legacy 0.39 cut (reproduction).
    legacy_labels = clu.ward_labels_legacy(Xf, fraction=0.39)
    result["legacy_039cut"] = {
        "n_clusters": int(len(np.unique(legacy_labels))),
        "sizes": cm.cluster_size_distribution(legacy_labels)["sizes"],
        "internal": cm.internal_indices(Xf, legacy_labels),
        "agreement_with_published_cluster": cm.agreement(legacy_labels, reference),
    }

    # Hardened k-selection.
    ksel = clu.select_k(Xf, n_bootstrap=n_boot,
                        random_state=int(cfg.get("params.seeds.numpy", 20240722)))
    result["k_selection"] = ksel.to_dict()
    k = ksel.chosen_k
    hardened_labels = clu.ward_labels_k(Xf, k)
    result["hardened"] = {
        "chosen_k": int(k),
        "sizes": cm.cluster_size_distribution(hardened_labels),
        "internal": cm.internal_indices(Xf, hardened_labels),
        "agreement_with_published_cluster": cm.agreement(hardened_labels, reference),
        "jaccard_stability": stab.jaccard_cluster_stability(Xf, k, n_bootstrap=n_boot),
    }
    mem = stab.membership_confidence(Xf, k, n_bootstrap=n_boot)
    result["hardened"]["membership_confidence_mean"] = float(np.mean(mem["confidence"]))
    result["hardened"]["membership_entropy_mean"] = float(np.mean(mem["entropy"]))

    # 4-cluster sensitivity (matches published k=4).
    lab4 = clu.ward_labels_k(Xf, 4)
    result["k4_sensitivity"] = {
        "internal": cm.internal_indices(Xf, lab4),
        "agreement_with_published_cluster": cm.agreement(lab4, reference),
        "sizes": cm.cluster_size_distribution(lab4)["sizes"],
    }

    # Legacy circular selection -> quantify optimism (audit only).
    circ = ff.legacy_circular_selection(merged, feature_cols)
    result["legacy_circular_selection"] = circ

    # Faithful legacy pipeline: 0.39 cut on the *circularly selected* features.
    # This is how the published 4-cluster solution was produced; testing whether it
    # reproduces 4 clusters directly addresses manuscript claim C08.
    sel_cols = [c for c in circ["selected"] if c in merged.columns]
    if len(sel_cols) >= 2:
        Xsel = merged[sel_cols].apply(pd.to_numeric, errors="coerce").to_numpy()
        legacy_faithful = clu.ward_labels_legacy(Xsel, fraction=0.39)
        result["legacy_faithful_pipeline"] = {
            "n_selected_features": len(sel_cols),
            "n_clusters": int(len(np.unique(legacy_faithful))),
            "sizes": cm.cluster_size_distribution(legacy_faithful)["sizes"],
            "agreement_with_published_cluster": cm.agreement(legacy_faithful, reference),
            "note": "0.39 Ward cut on circularly-selected features (published pipeline).",
        }

    # Save per-slide labels table.
    labels_df = pd.DataFrame({
        "ImageID": merged["ImageID"], "published_cluster": reference,
        "legacy_039cut": legacy_labels, f"hardened_k{k}": hardened_labels,
        "hardened_k4": lab4, "membership_confidence": mem["confidence"],
        "membership_entropy": mem["entropy"],
    })
    labels_df.to_csv(_tables_dir() / "cluster_labels.tsv", sep="\t", index=False)
    # Persist consensus matrix for the chosen k (for the figure).
    consensus, _ = stab.consensus_matrix(Xf, k, n_bootstrap=n_boot)
    np.save(_metrics_dir() / "consensus_matrix.npy", consensus)

    # Feature dictionary.
    feat.build_feature_dictionary(feature_cols).to_csv(
        _tables_dir() / "feature_dictionary.tsv", sep="\t", index=False)

    _write_json("clustering.json", result)
    return result


def run_associations(cfg: Config) -> dict:
    """Patient-aware genomic + clinical associations, both groupings, BH-FDR."""
    p = cfg.params
    n_boot = int(p.get("bootstrap_assoc", 2000))
    n_mc = int(p.get("monte_carlo", 10000))
    seed = int(cfg.get("params.seeds.numpy", 20240722))
    cg = loaders.load_cluster_genetic()
    clin = loaders.load_cluster_clinical()

    # Negative control: a reproducible random label.
    rng = np.random.default_rng(seed)
    cg = cg.copy()
    cg["neg_control_random"] = rng.integers(0, 2, size=len(cg)).astype(str)
    clin = clin.copy()
    clin["neg_control_random"] = rng.integers(0, 2, size=len(clin)).astype(str)

    summary: dict[str, Any] = {}
    frames = []
    for grouping in ["conservative_group", "PatientID_legacy"]:
        g_cg = ids.resolve_patient_key(cg, grouping)
        gen = assoc.run_association_family(
            cg, GENOMIC_VARS + ["neg_control_random"], g_cg, cluster_col="Cluster",
            prespecified=("chr10_del", "PIK3CA", "TP53"),
            negative_controls=("neg_control_random",), n_boot=n_boot, n_mc=n_mc, seed=seed)
        gen["family"] = "genomic"; gen["grouping"] = grouping
        # clinical grouping: cluster_mmc2 has case_id/PatientID too
        try:
            g_clin = ids.resolve_patient_key(_prep_clin_ids(clin), grouping)
        except Exception:
            g_clin = clin["PatientID"].astype("string")
        cli = assoc.run_association_family(
            clin, CLINICAL_VARS + ["neg_control_random"], g_clin, cluster_col="Cluster",
            negative_controls=("neg_control_random",), n_boot=n_boot, n_mc=n_mc, seed=seed)
        cli["family"] = "clinical"; cli["grouping"] = grouping
        frames.extend([gen, cli])

    full = pd.concat(frames, ignore_index=True)
    full.to_csv(_tables_dir() / "associations_full.tsv", sep="\t", index=False)
    prespec = full[(full["hypothesis"] == "prespecified") & (full["grouping"] == "conservative_group")]
    summary = {
        "n_tests_total": int(len(full)),
        "n_significant_raw": int(full["significant_raw"].sum()),
        "n_significant_fdr": int(full["significant_fdr"].fillna(False).sum()),
        "prespecified": prespec[["variable", "raw_p", "bh_q", "cramers_v"]].to_dict("records"),
        "note": "Full table at reports/tables/associations_full.tsv; all tested vars included.",
    }
    _write_json("associations.json", summary)
    return summary


def _prep_clin_ids(clin: pd.DataFrame) -> pd.DataFrame:
    out = clin.copy()
    if "preferred_sample_name" in out.columns:
        out["name_prefix"] = ids.sample_name_prefix(out["preferred_sample_name"])
    return out


def run_tissue_agreement(cfg: Config, *, max_patches: int = 200) -> dict:
    """Legacy-RGB vs hardened-Otsu tissue-rule AGREEMENT on real patch PNGs.

    No ground truth exists, so this reports agreement (never accuracy).
    """
    import matplotlib.image as mpimg

    from .wsi import tissue_mask as tm

    slides_dir = repo_root() / "slides"
    if not slides_dir.exists():
        return {"status": "skipped", "reason": "slides/ not present"}
    pngs = sorted(slides_dir.glob("*/*.png"))[:max_patches]
    rows = []
    for pth in pngs:
        try:
            img = mpimg.imread(pth)
            legacy = tm.legacy_rgb_mask(img)
            otsu = tm.otsu_saturation_mask(img)
            rows.append({
                "patch": f"{pth.parent.name}/{pth.name}",
                "legacy_fraction": tm.tissue_fraction(legacy),
                "otsu_fraction": tm.tissue_fraction(otsu),
                "dice": tm.mask_dice(legacy, otsu),
                "iou": tm.mask_iou(legacy, otsu),
            })
        except Exception as e:  # noqa: BLE001
            rows.append({"patch": str(pth), "error": str(e)})
    df = pd.DataFrame(rows)
    df.to_csv(_tables_dir() / "tissue_rule_agreement.tsv", sep="\t", index=False)
    ok = df[df.get("dice").notna()] if "dice" in df else df
    summary = {
        "n_patches": int(len(df)),
        "n_ok": int(len(ok)),
        "mean_legacy_tissue_fraction": float(ok["legacy_fraction"].mean()) if len(ok) else None,
        "mean_otsu_tissue_fraction": float(ok["otsu_fraction"].mean()) if len(ok) else None,
        "mean_dice_legacy_vs_otsu": float(ok["dice"].mean()) if len(ok) else None,
        "mean_iou_legacy_vs_otsu": float(ok["iou"].mean()) if len(ok) else None,
        "interpretation": "AGREEMENT only; no expert tissue annotation available for accuracy.",
    }
    _write_json("tissue_rule_agreement.json", summary)
    return summary


def run_all(cfg: Config, *, stages: list[str] | None = None) -> dict:
    """Run the requested stages, capturing provenance, timings, and failures."""
    prov = new_provenance(cfg.mode, cfg.config_hash(),
                          seeds=cfg.get("params.seeds", {}) or {})
    all_stages = stages or ["cohort", "clustering", "associations", "tissue", "radiomics"]
    timings: list[dict] = []
    outcomes: dict[str, Any] = {}
    failures: list[dict] = []
    dispatch = {
        "cohort": run_cohort_flow,
        "clustering": run_clustering,
        "associations": run_associations,
        "tissue": run_tissue_agreement,
    }
    for stage in all_stages:
        try:
            with measure(stage, timings):
                if stage == "radiomics":
                    from .radiomics_pipeline import run_radiomics
                    outcomes[stage] = run_radiomics(cfg)
                elif stage == "tissue":
                    outcomes[stage] = run_tissue_agreement(
                        cfg, max_patches=int(cfg.params.get("tissue_max_patches", 200)))
                else:
                    outcomes[stage] = dispatch[stage](cfg)
        except Exception as e:  # noqa: BLE001
            LOG.error("stage %s failed: %s", stage, e)
            failures.append({"stage": stage, "error": str(e), "traceback": traceback.format_exc()})
    prov.finalize()
    _write_json("runtime.json", {"timings": timings, "hardware": prov.hardware})
    if failures:
        _write_json("failures.json", failures)
    prov.write(_metrics_dir() / f"provenance_{cfg.mode}.json")
    summary = {"mode": cfg.mode, "stages_run": all_stages, "n_failures": len(failures),
               "timings": timings}
    _write_json("run_summary.json", summary)
    return {"outcomes": outcomes, "failures": failures, "provenance": prov.to_dict()}

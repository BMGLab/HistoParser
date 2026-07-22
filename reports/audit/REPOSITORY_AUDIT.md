# HistoParser Repository & Data Audit

- **Repository:** BMGLab/HistoParser
- **Audited commit SHA:** `2b4e176db886c22f5e89cb0af71b443b664ea96c`
- **Branch:** `claude/markdown-tasks-pxzoga`
- **Audit date:** 2026-07-22
- **Auditor role:** computational pathology engineering / biostatistics / research-software maintenance
- **Working-tree state at audit start:** clean (no uncommitted user changes).

This document records what the local checkout actually contains, confirms (with
file/line evidence) the twelve known issues supplied in the task brief, and
records additional issues discovered during the audit. It is descriptive: no
original file was modified or deleted to produce it. All new code and analysis
are added under `src/`, `configs/`, `benchmarks/`, `tests/`, and `reports/`
without changing the legacy scripts.

---

## 1. What is in the repository

### 1.1 Legacy scripts (preserved, unchanged)

| Stage | Path | Purpose |
|---|---|---|
| Sampling | `Sampling/sampling.py` | Grid patch extraction from one hard-coded WSI |
| Feature extraction (density) | `Feature_Extraction/feature_extraction_density.py` | HistomicsTK nuclei features; min-count resampled aggregation → `output_density/` |
| Feature extraction (normal) | `Feature_Extraction/feature_extraction_normal.py` | Same features; plain mean aggregation → `output/` |
| Feature merge | `Feature_Extraction/mean_features.py` | Concatenate per-slide mean CSVs → `all_density_features_histopathology.csv` |
| Feature selection | `Feature_selection/feature_selection.py` | KMeans(k=3) pseudo-labels → ANOVA/MI/RF union → `selected_features.csv` |
| Clustering | `Clustering/clustering_selected_features.py` | Ward linkage, cut at 0.39×max distance; PCA/UMAP/heatmap |
| MRI import | `MR/mr_feature_list.py` | Filter 18 subjects from CaPTk CSVs → `cleaned_subjects_data.csv` |
| MRI feature selection | `MR/feature_selection.py` | KMeans(k=3) pseudo-labels → ANOVA/MI/RF union |
| MRI feature list | `MR/mr_feature_list.py` | (see above) |
| Histo↔MRI merge | `HistoandMR/all_features.py` | Hard-coded 18-patient PatientID/ImageID/SubjectID map → `mr_and_histo.csv` |
| Cluster–clinical assoc | `Cluster_result_analysis/cluster_and_clinical_analysis.py` | χ² of Cluster vs clinical vars on `cluster_mmc2.csv` |
| Cluster–genetic assoc | `Cluster_result_analysis/cluster_and_genetic_analysis.py` | χ² of Cluster vs genomic vars on `cluster_genetic.csv` |

### 1.2 Data actually present in git

| Data | Location | Shape / count | Notes |
|---|---|---|---|
| Sampled patches (PNG) | `slides/<ImageID>/patch_<y>_<x>.png` | 71 folders, 720 PNG (70×10 + 1×20) | Real 1024² level-0 patches; **committed despite `.gitignore`** |
| Per-patch histo features | `output_density/<ImageID>/*.png_features.csv` | 70 folders | Density (min-count resampled) aggregation |
| Per-slide mean histo features | `output_density/<ImageID>/<ImageID>_mean_features.csv` | 69 present (1 missing) | 72 features + `ImageID`; `7316UP-1352` missing its mean file |
| Per-patch histo features (normal) | `output/<ImageID>/...` | 38 folders | Plain-mean aggregation (subset) |
| Cluster + genomics | `Cluster_result_analysis/cluster_genetic.csv` | 69 × 28 | `ImageID,PatientID,Cluster(1..4)` + 22 genomic/clinical cols |
| Cluster + clinical | `Cluster_result_analysis/cluster_mmc2.csv` | 69 × 45 | `case_id,ImageID,PatientID,Cluster` + UPENN-GBM clinical metadata |
| CaPTk radiomics | `MR/radiomic_features_CaPTk/Radiomic_Features_CaPTk_{segm,automaticsegm}_<MOD>_<REGION>.csv` | 66 files, each 231 × 145 | `SubjectID` + 144 features per (segmentation × modality × region) |
| Cleaned MRI (18 subjects) | `MR/cleaned_subjects_data.csv` | 18 × 2305 | Legacy merge of all CaPTk files for 18 SubjectIDs |
| Merged histo+MRI | `HistoandMR/mr_and_histo.csv` | 18 × 2379 | One row per patient (NOT the 38-obs matrix; no Cluster column) |
| CaPTk params | `MR/fe_params_UPENN-GBM_CaPTk.csv` | — | Extraction parameters |
| Legacy figures | `Outputspdf/*.pdf,*.png` | 5 | dendrogram, heatmap, pca, umap, feature_importance |

### 1.3 What is NOT present (see `MISSING_INPUTS.md`)

- Whole-slide images (`.ndpi`/`.svs`) — only the 10 pre-extracted patches per slide.
- Microns-per-pixel / objective-power metadata (no WSI to read it from).
- The `thesis_codes_deneme/radiology_mapping.csv` referenced by the clustering
  script (`Clustering/clustering_selected_features.py:35`) — **absent**; the
  clustering script cannot run as written.
- Any manual tissue or nuclear ground-truth annotations.
- Raw MRI volumes / segmentation masks (only CaPTk feature CSVs).
- `LICENSE` file (see `LICENSE_DECISION.md`).
- Any radiomics LOPO / cross-validation / cluster-merge (1+4→3) code (issue 11).

---

## 2. Confirmation of the twelve known issues (file/line evidence)

1. **HistoPath vs HistoParser naming.** `README.md:1` title "HistoPath"; clone
   URL `README.md` "git clone https://github.com/BMGLab/HistoPath.git". Confirmed.
2. **Unseeded shuffle + hard-coded path.** `Sampling/sampling.py:37`
   `random.shuffle(grid_positions)` (no seed); `Sampling/sampling.py:85`
   `slide_path = '/Users/gozdesimsek/Desktop/thesis/.../7316UP-1206.ndpi'`. Confirmed.
3. **Pixel patches at level 0; no MPP/magnification.** `Sampling/sampling.py:50`
   `slide.read_region((random_x, random_y), 0, (patch_size, patch_size))` — level
   0, 1024 px, no MPP read anywhere. Confirmed.
4. **RGB tissue rule = all three channels < threshold.** `Sampling/sampling.py:79`
   `np.sum(np.all(patch_np < threshold, axis=-1))` with `threshold=200`
   (`Sampling/sampling.py:66`). No artifact handling. Confirmed.
5. **Aggregation equalizes to minimum nuclei count.**
   `Feature_Extraction/feature_extraction_density.py:146-163`: `min_rows = min(...)`,
   `df.sample(n=min_rows, random_state=42)`, `pd.concat(...,axis=0).mean(axis=0)`.
   The five category dataframes (intensity/morphometry/haralick/gradient/fsd) are
   appended as *separate* frames (`:219-223`), so `concat(axis=0)` unions columns
   and `.mean()` skips NaN column-wise — mixing categories as rows. Confirmed.
6. **File-name drift across stages.** `mean_features.py:60` writes
   `all_density_features_histopathology.csv`; `feature_selection.py:23` reads
   `all_density_mean_features.csv`; `clustering_selected_features.py:32` reads
   `histopathology_selected_features.csv` while `feature_selection.py:96` writes
   `selected_features.csv`. Three inconsistent names; the chain does not connect
   without manual renaming. Confirmed.
7. **Circular cluster-informed feature selection.**
   `Feature_selection/feature_selection.py:34-35` `KMeans(n_clusters=3)` builds
   labels on the full matrix; lines 39-63 select features (ANOVA/MI/RF) that
   reproduce those labels; the selected features are then re-clustered downstream.
   Uses **k=3** here while Ward downstream reports **4** clusters. Confirmed.
8. **Ward cut at 0.39×max distance, undocumented.**
   `Clustering/clustering_selected_features.py:79`
   `threshold = 0.39 * np.max(linkage_matrix[:, 2])`. No stability/prespecified
   rationale. Confirmed.
9. **Global scaling / selection (no train-fold isolation).**
   `feature_selection.py:31` and `clustering_selected_features.py:64` scale on the
   whole matrix; `MR/feature_selection.py:32` likewise. No CV, no fold isolation
   anywhere. Confirmed.
10. **Pseudoreplication / patient leakage risk.** `cluster_genetic.csv` has 69
    slides over 34 `PatientID`s (2 patients ×1 slide, 29 ×2, 3 ×3). No code holds a
    patient's slides together. Confirmed — and see issue 13 (new) on ID integrity.
11. **No radiomics LOPO code.** Repo-wide search for
    `lopo|leaveonegroup|leave.one|cross.val|StratifiedGroup` returns nothing.
    `MR/feature_selection.py` does the same circular KMeans→ANOVA/MI/RF as histo;
    there is **no** leave-one-person-out model, no cluster-merge (1+4→3) code, and
    no per-region ET/NC/ED classifier. The manuscript's LOPO/15-feature/3-class
    claims have **no supporting code** in this checkout. Confirmed.
12. **Script-oriented; no packaging/tests/CI/license/provenance.** No
    `pyproject.toml`, `setup.py`, `tests/`, `.github/`, `LICENSE`, or provenance
    capture existed before this work. `requirements.txt` uses only lower-bound
    pins. Confirmed.

## 3. Additional issues discovered

13. **CRITICAL — corrupted / misaligned patient-identifier column.** In
    `cluster_genetic.csv`, `preferred_sample_name` (e.g. `C219555-TP`) encodes the
    sample's own case, yet the `PatientID` column disagrees:
    - `PatientID` equals the sample-name prefix in only **10/69 (14%)** of rows.
    - `PatientID != case_id` in **59/69** rows.
    - Grouping by `case_id` (or the name prefix) yields **25** patients; grouping
      by `PatientID` yields **34**. 8 `case_id`s map to >1 `PatientID` and 7
      `PatientID`s map to >1 `case_id` — the two partitions cross-cut.
    Example: `ImageID 7316UP-19` has `PatientID=C217710` but
    `preferred_sample_name=C219555-TP` / `case_id=C219555`; `ImageID 7316UP-35` has
    `PatientID=C219555` but name `C224106-TP`. The `PatientID` column looks
    row-shifted relative to the sample identity. Because the manuscript's "34
    patients" equals the `PatientID` count and the 18-patient radiomics map keys on
    `PatientID`, **the choice of grouping key changes both the reported patient
    count and every patient-aware fold/association.** This is flagged as a blocking
    item for final scientific interpretation (see `MISSING_INPUTS.md`). The
    pipeline still runs: the patient-grouping key is configurable, and the hardened
    default builds a **leakage-safe "conservative" group** = connected components
    over all three identifiers, so no two observations that share *any* identifier
    can land in different folds. The legacy `PatientID` grouping is retained as a
    labelled sensitivity analysis.
14. **Localized boolean values.** Genomic boolean columns in `cluster_genetic.csv`
    (`chr10_del`, `chr7_amp`, `codel_1p_19q`, `is_gcimp`, `TERTp_mut`) contain
    Turkish spreadsheet literals `DOĞRU`/`YANLIŞ` (TRUE/FALSE) rather than
    True/False. Any parser keying on English booleans silently mis-handles them.
15. **Global mutable state in extraction.**
    `feature_extraction_density.py:35` uses a module-level `cfg` object mutated
    per image — not thread/parallel safe and error-prone; noted for the hardened
    rewrite.
16. **Legacy χ² on sparse tables.** `cluster_and_genetic_analysis.py:88` and
    `cluster_and_clinical_analysis.py:86` call `stats.chi2_contingency` on small
    R×C tables (many expected counts < 5) with no exact/Monte-Carlo alternative and
    no multiple-comparison correction — asymptotic p-values are unreliable here.
17. **`.gitignore` ineffective for already-tracked data.** `.gitignore` lists
    `output`, `output_density`, `slides`, but all three are already tracked, so the
    ignore has no effect and ~700 PNGs + ~1200 CSVs live in history.
18. **`output/` vs `output_density/` divergence.** Two aggregation conventions are
    both committed (plain mean vs min-count-resampled mean) with overlapping names;
    downstream scripts reference only the density variant, but the divergence is
    undocumented.

See `ISSUE_LEDGER.tsv` for severity, scientific impact, proposed fix, and status.

---

## 4. Counts at each stage (exact denominators)

| Stage | Unit | Count | Source |
|---|---|---|---|
| Sampled slides (patches present) | ImageID folders | 71 | `slides/` |
| Slides with per-slide mean features | ImageID | 69 | `output_density/*/*_mean_features.csv` |
| Patches with features | patch CSVs | ~700 | `output_density/` |
| Histology cohort (clustered) | slides | 69 | `cluster_genetic.csv` |
| Histology patients (by PatientID / by case_id) | patients | 34 / 25 | `cluster_genetic.csv` (see issue 13) |
| Morphology clusters | clusters | 4 (1:20, 2:25, 3:14, 4:10) | `cluster_genetic.csv[Cluster]` |
| Radiomics subjects | SubjectID | 18 | `cleaned_subjects_data.csv` |
| Radiomics observations (slide×MRI join) | rows | **38** | 18 SubjectIDs → all their slides in `cluster_genetic.csv` |
| Radiomics obs cluster distribution | — | 1:5, 2:14, 3:13, 4:6 | reconstructed join |
| CaPTk features per (segm×mod×region) | features | 144 | any CaPTk CSV |
| Histology nuclear features | features | 72 | any `*_mean_features.csv` |

The 38-observation / 18-patient radiomics matrix is **reconstructable from data
in the repository** and matches the manuscript exactly; it is regenerated by
`histoparser build-radiomics` (see `RESULTS_FROM_CODE.md`).

---

## 5. Reproducibility posture

- The **downstream** histopathology analysis (aggregation → filtering → clustering
  → association) and the **entire** radiomics prediction benchmark are runnable
  from data already in the repository, and are executed by this work.
- The **upstream** WSI stages (sampling, tissue masking on WSIs, HistomicsTK
  nuclei/feature extraction, and all segmentation/feature-robustness comparators)
  are **not** runnable here: no WSIs, no HistomicsTK/OpenSlide, no ground-truth
  annotations. They are implemented as executable, tested modules and adapters
  with tiny fixtures, gated behind data validators, and documented in
  `MISSING_INPUTS.md`. A partial, honest tissue-rule *agreement* comparison is
  run on the 720 real patch PNGs (labelled agreement, not accuracy).
- No manuscript number is fabricated. Every regenerated value is written to a
  machine-readable file under `reports/metrics/` and surfaced in
  `reports/manuscript/RESULTS_FROM_CODE.md`.

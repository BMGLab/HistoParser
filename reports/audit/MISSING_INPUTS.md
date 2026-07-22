# Missing Inputs & Required Actions

This report lists every input the full HistoParser workflow needs but that is
**not present in this checkout**, the exact consequence, and the concrete action
required. Nothing here is fabricated or worked around silently: each dependent
analysis is implemented as executable, tested code gated behind a data validator
that fails with an actionable message when the input is absent.

Legend for **Blocking?**: `hard` = analysis cannot run at all; `soft` = a
degraded/agreement-only version runs on available data; `interpretation` = the
pipeline runs but a scientific conclusion needs author confirmation.

| # | Missing input | Consequence | Blocking? | Required action |
|---|---|---|---|---|
| 1 | **Whole-slide images** (`.ndpi`/`.svs`) | Sampling, tissue masking on WSIs, HistomicsTK nuclei/feature extraction cannot be re-run. Only 10 pre-extracted patches/slide exist. | hard (upstream) | Place WSIs under a configured `wsi_dir`; set `data_paths.yaml`. Feature CSVs already in `output_density/` let all downstream analysis run without them. |
| 2 | **MPP / objective-power metadata** | Physical-resolution harmonization (hardened requirement B1) cannot be enforced; patch scale unverified. | hard (for scale harmonization) | Provide WSIs (MPP read from OpenSlide) or a per-slide MPP override table at `data/manifests/mpp_overrides.tsv`. |
| 3 | **`thesis_codes_deneme/radiology_mapping.csv`** | The legacy `Clustering/clustering_selected_features.py` references it (line 35) and cannot run. | soft | Reconstructed from `cluster_genetic.csv` (`ImageID`→`PatientID`) and the 18-patient map embedded in `HistoandMR/all_features.py`; a canonical `data/manifests/id_map.tsv` is generated. Author should confirm. |
| 4 | **HistomicsTK + OpenSlide + system libs** | Kofahi segmentation and 72-feature extraction cannot be recomputed; the segmentation/feature-robustness comparators cannot run. | hard (component benchmarks) | Install in an isolated env/container (see `environment.yml`, `benchmarks/adapters/`). Extracted features are reused meanwhile. |
| 5 | **Ground-truth tissue / nuclear annotations** | No *accuracy* claims for tissue masking or segmentation are possible — only method **agreement**. | interpretation | Use `data/annotations/README.md` package to collect ≥1 blinded expert annotation set, or load public annotated data (PanNuke brain subset) via the provided loader. |
| 6 | **Segmentation comparators** (StarDist, HoVer-Net, HistoQC, QuPath, CellProfiler) | Cross-method segmentation/feature comparison not executed. | hard (optional benchmarks) | Provided as isolated adapters with explicit failure records; install per-tool envs to enable. Not required for the primary radiogenomic proposition. |
| 7 | **Raw MRI volumes / masks** | PyRadiomics IBSI re-extraction and MRI QC cannot run; only CaPTk feature CSVs are available. | hard (optional) | Provide NIfTI volumes + masks; otherwise CaPTk features are used as the radiomics source (primary path). |
| 8 | **External GBM WSI cohort** (TCGA-GBM) with matched metadata | External-transfer validation of clusters cannot be run. | hard (optional) | Provide frozen feature dictionary + cohort; loader stub documents the access/metadata barrier. |
| 9 | **License / author sign-off** | Cannot add a license (see `LICENSE_DECISION.md`). | interpretation | Authors choose a license; do not infer. |

## Blocking-for-interpretation item requiring author confirmation

**Patient identity / grouping (issue 13, CRITICAL).** The `PatientID` column in
`cluster_genetic.csv` disagrees with the sample-embedded identity
(`preferred_sample_name` / `case_id`) in 59/69 rows and yields a different patient
count (34 vs 25). Every patient-aware fold and association depends on which key is
authoritative. **The pipeline runs regardless** — grouping is configurable and the
hardened default uses a leakage-safe connected-component "conservative" group — but
the authors must confirm the correct patient identity before the patient count and
grouped results are stated in the manuscript. Until then, results are reported for
both the legacy `PatientID` grouping and the conservative grouping, clearly
labelled.

## What DID run on available data (no missing input)

- Histopathology feature aggregation, cluster-independent filtering, k-selection
  with stability, and 4-cluster reproduction — from `output_density/` + `cluster_genetic.csv`.
- Patient-aware genomic/clinical association testing — from `cluster_genetic.csv` + `cluster_mmc2.csv`.
- **Full radiomics nested LOPO CV** (the manuscript's centerpiece claim) — from
  the CaPTk CSVs + reconstructed 38-obs/18-patient cluster targets.
- A tissue-rule **agreement** comparison (legacy RGB vs Otsu/HSV) on the 720 real
  patch PNGs (labelled agreement, not accuracy — no ground truth).
- Runtime measurement of every executed stage.

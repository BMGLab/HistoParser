# Limitations

This document states the limitations that must accompany any HistoParser manuscript
claim. It is deliberately conservative; several items are load-bearing for how
results may be phrased.

## Data and identity

1. **Patient-identifier corruption (critical).** In `cluster_genetic.csv` the
   `PatientID` column disagrees with the sample-embedded identity
   (`preferred_sample_name`/`case_id`) in 59/69 rows and yields 34 vs 25 patients
   depending on the key. Because the 18-patient radiomics map keys on `PatientID`,
   the choice of grouping changes both the reported patient count and every
   patient-aware fold/association. Results are reported for a leakage-safe
   conservative grouping and for the legacy grouping; **the correct patient identity
   must be confirmed by the authors** before a patient count is stated.
2. **No whole-slide images.** Only 10 pre-extracted 1024² level-0 patches per slide
   are present. Sampling, tissue masking on WSIs, and HistomicsTK nuclei/feature
   extraction cannot be re-run here; the extracted 72-feature CSVs are reused.
3. **No physical-resolution metadata.** Microns-per-pixel/objective power are
   unavailable, so patch scale is not harmonized across scanners/magnifications.
4. **No ground-truth tissue or nuclear annotations.** Tissue and segmentation
   comparisons are therefore limited to method **agreement**, never accuracy.
5. **MRI is CaPTk-derived only.** Raw volumes/masks are absent, so IBSI-style
   re-extraction (PyRadiomics) and MRI QC cannot be performed.
6. **NC region coverage.** The legacy cleaned MRI matrix dropped the entire NC
   region; the hardened pipeline recovers NC from `automaticsegm` CaPTk files with
   in-fold imputation for the few missing subject×file cells.

## Design and statistics

7. **Small sample.** The MRI→cluster analysis has 38 observations from 18 patients;
   14 patients carry slides with *different* cluster labels, so the patient-level
   target is genuinely heterogeneous. Nested tuning is unstable at this size, so a
   prespecified low-complexity primary model is used. Confidence intervals are wide.
8. **Transductive targets.** Cluster targets were discovered from the whole cohort;
   the historical-target analysis is therefore transductive/exploratory. An
   inductive sensitivity (per-fold clustering with Hungarian alignment to frozen
   centroids) is reported but is itself limited by small per-fold class support.
9. **Cluster stability.** The 4-cluster solution is not strongly stable (per-cluster
   Jaccard well below 1) and the 0.39 distance cut is not robust to feature choice;
   a prespecified stability rule may select a different k.
10. **Merging clusters 1 and 4.** Merging improves 3-class prediction but is
    **not** biologically validated; it is treated as exploratory/performance-driven
    unless an a-priori biological rationale is supplied.
11. **Associations are exploratory.** Even patient-aware, several historically
    "significant" genomic associations do not survive Benjamini-Hochberg FDR; these
    should be reported as hypothesis-generating with effect sizes and CIs.

## Software and comparators

12. **Comparators not executed.** HistoQC, StarDist, HoVer-Net, TIAToolbox,
    CellProfiler, QuPath, PyRadiomics, and deep encoders are not installed here;
    each leaves an explicit failure record rather than a fabricated number. Enabling
    them requires isolated environments/containers.
13. **No external cohort.** External transfer (e.g. TCGA-GBM) was not run; the
    access/metadata barrier is documented.

## Governance

14. **No license.** The repository is currently unlicensed; a license must be chosen
    by the authors (`reports/audit/LICENSE_DECISION.md`).

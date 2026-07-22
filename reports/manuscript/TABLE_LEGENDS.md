# Table Legends

All tables are machine-generated under `reports/tables/` (TSV) and `reports/metrics/`
(JSON); the JSON/TSV files are the source of truth for every manuscript number.

**Table — Cohort and sample flow (`reports/metrics/cohort_flow.json`,
`reports/tables/sample_flow.mmd`).** Exact counts at each stage: slides clustered,
slides with features, nuclear features, patient counts under each grouping
definition, morphology-cluster distribution, and slides-per-patient. The `.mmd` file
is a Mermaid flow description generated from the actual counts.

**Table — Software / comparator / hardware (`reports/tables/comparator_status.tsv`,
`reports/metrics/provenance_*.json`).** Each comparator's role, status
(available/unavailable), version, and — when unavailable — the exact reason and
install hint. Provenance JSON records package versions, OS, CPU/RAM/GPU, git SHA,
seeds, timings, and command line for the run.

**Table — Feature dictionary (`reports/tables/feature_dictionary.tsv`).** The 72
nuclear descriptors with category (intensity/morphometry/texture/gradient/Fourier),
source, units, default aggregation, and missing/degenerate-nucleus handling.

**Table — Feature filtering (`reports/tables/feature_filtering.tsv`).** Every feature
with kept/removed status and the reason (missingness, near-zero variance, or
correlation-redundant), for the cluster-independent hardened preprocessing.

**Table — Cluster labels & membership (`reports/tables/cluster_labels.tsv`).**
Per-slide published cluster, legacy 0.39-cut label, hardened-k label, k=4 label, and
bootstrap membership confidence/entropy.

**Table — Cluster selection & stability (`reports/metrics/clustering.json`).**
Silhouette/CH/DB and consensus ARI across k=2..8, chosen k with the decision rule,
per-cluster Jaccard stability, and agreement (ARI/AMI/NMI/VI) of legacy, hardened,
and k=4 solutions with the published clusters.

**Table — Complete clinical/genomic associations (`reports/tables/associations_full.tsv`).**
Every tested variable (genomic and clinical), for both patient groupings, with test
used, n patients, table shape, minimum expected count, raw p, BH-FDR q, Cramér's V
with bootstrap CI, odds ratio (2×2), hypothesis label (prespecified/exploratory/
negative-control), and significance flags. Non-significant results are included.

**Table — Patient-level radiomics performance (`reports/tables/radiomics_performance.tsv`,
`radiomics_primary_ci.tsv`).** Observation- and patient-level accuracy, balanced
accuracy, macro/weighted F1, macro precision/recall, MCC, Cohen's kappa, and AUROC
(NA with reason where undefined) for every region×model, plus bootstrap 95% CIs and
permutation p-values for the primary model.

**Table — Fold-wise feature selection (`reports/tables/radiomics_selection_frequency.tsv`,
`radiomics_modality_contribution.tsv`).** Out-of-fold selection frequency per feature
and aggregated by modality×region — reported instead of a single global top-15 list.

**Table — Ablation: legacy vs hardened (`reports/metrics/clustering.json`,
`radiomics.json`).** Legacy circular-selection union size and 0.39-cut cluster count
vs hardened stability-selected k; legacy ET+ED-only radiomics vs hardened
automaticsegm ET/NC/ED; 4-class vs 3-class-merge sensitivity; historical vs inductive
targets — to quantify the optimism of the legacy choices.

**Table — Runtime / resource (`reports/metrics/runtime.json`).** Wall/CPU time and
peak Python memory per executed stage, with captured hardware.

**Table — Failures / exclusions (`reports/metrics/failures.json`,
`comparator_status.tsv`, sampling ledger).** Every stage failure, unavailable
comparator, and excluded slide/feature/fold with its reason — nothing dropped
silently.

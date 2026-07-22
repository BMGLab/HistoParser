# Methods (generated from the executed configuration)

**Mode:** `hardened_primary`  **Config hash:** `6ec33dd64bb3`

## Data flow
WSIs (absent in this checkout; 10 pre-extracted patches/slide present) -> 72
HistomicsTK nuclear features per slide (Reinhard normalization, Macenko/PCA
deconvolution, Kofahi segmentation; features reused from `output_density/`) ->
per-slide feature matrix -> cluster-independent filtering -> Ward clustering.
In parallel, CaPTk radiomics (automaticsegm, regions
['ET', 'NC', 'ED']) are joined to morphology clusters to form
38 observations from 18 MRI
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
removal, median imputation, standardization, and top-15
ANOVA feature selection, then the prespecified L2 multinomial logistic model
(class-weighted). Out-of-fold predictions drive observation- and patient-level
metrics; subject-cluster bootstrap CIs and a subject-aware label-permutation null
quantify uncertainty. Historical (transductive) and inductive (per-fold clustering
with Hungarian alignment to frozen centroids) targets are both evaluated, plus a
labelled 4-class-vs-3-class-merge sensitivity.

## Software & seeds
See `reports/manuscript/FINAL_RUN_SUMMARY.json` (provenance block) for package
versions, hardware, git SHA, and seeds.

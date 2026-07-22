# Figure Legends

All figures are generated from tidy metrics under `reports/metrics/` and
`reports/tables/` by `histoparser.plotting.figures` (colourblind-safe Okabe-Ito
palette; vector PDF/SVG + 300-dpi PNG; sample counts and uncertainty shown).

**Figure — Cluster-number selection (`fig_cluster_k_selection`).** Internal validity
and stability indices versus the number of Ward clusters k over the prespecified
range k=2..8, computed on the cluster-independently filtered 72-feature matrix of the
histology slides. Left panel: silhouette and mean bootstrap-consensus adjusted Rand
index (ARI), with the stability-selected k marked. Right panel: Calinski-Harabasz
(higher better) and Davies-Bouldin (lower better). The selected k follows the
preregistered decision rule, not visual preference; the published k=4 is a labelled
sensitivity. Source: `clustering.json`.

**Figure — Bootstrap consensus matrix (`fig_consensus_matrix`).** Sample×sample
co-clustering frequency over bootstrap resamples at the selected k; block structure
indicates stable groupings, diffuse structure indicates instability. Source:
`consensus_matrix.npy`.

**Figure — Radiomics LOPO performance (`fig_radiomics_performance`).** Out-of-fold
balanced accuracy for predicting morphology cluster from CaPTk MRI radiomics, by
region (ET/NC/ED) and model (majority and stratified baselines, L2 logistic, linear
SVC, random forest), under leave-one-person-out nested CV (n observations from 18
patients). Black whiskers show the subject-cluster bootstrap 95% CI for the
prespecified primary model; the dotted line is 4-class chance. Source:
`radiomics_performance.tsv`, `radiomics_primary_ci.tsv`.

**Figure — Out-of-fold confusion matrices (`fig_radiomics_confusion`).** Confusion
matrices built solely from out-of-fold predictions of the primary model, per region.
Source: `radiomics.json` (`confusions`).

**Figure — Cluster–genomic associations (`fig_associations_genomic`).** Effect size
(Cramér's V) for each genomic variable's patient-level association with morphology
cluster, annotated with raw p and BH-FDR q; prespecified hypotheses highlighted; a
star marks q<0.05. Bars are ordered by effect size; the complete tested-variable
table (including non-significant and clinical variables and negative controls) is
`associations_full.tsv`. Source: `associations_full.tsv`.

**Figure — Tissue-rule agreement (`fig_tissue_agreement`).** Left: per-patch tissue
fraction under the legacy RGB rule versus the hardened Otsu-saturation rule on real
patches (identity line shown). Right: distribution of per-patch Dice between the two
masks. Labelled AGREEMENT (no ground truth); not accuracy. Source:
`tissue_rule_agreement.tsv`.

**Figure — Fold-stable feature selection (`fig_modality_contribution`).** Mean
out-of-fold selection frequency of MRI features by modality×region for the primary
model, summarizing which modalities/regions are consistently informative rather than
a single global top-k list. Source: `radiomics_modality_contribution.tsv`.

> If the evidence does not justify a main-figure slot (e.g. segmentation overlays,
> which require WSIs/annotations absent here), the item is deferred to supplementary
> rather than manufactured. See `reports/audit/MISSING_INPUTS.md`.

# Results (generated from machine-readable metrics)

Every number below is loaded from `reports/manuscript/FINAL_RUN_SUMMARY.json` and carries a bracketed source-key annotation of the form `src: dotted.key`. Regenerate with `histoparser report`.

## Cohort and sample flow

- Slides clustered: **69** `[src: cohort.n_slides_clustered]`.
- Nuclear features per slide: **72** `[src: cohort.n_features_histology]`.
- Patients by grouping: PatientID=34 `[src: cohort.patient_grouping_counts.PatientID_legacy]`, case_id=25 `[src: cohort.patient_grouping_counts.case_id]`, conservative=26 `[src: cohort.patient_grouping_counts.conservative_group]`.
- Cluster distribution: {'1': 20, '2': 25, '3': 14, '4': 10} `[src: cohort.cluster_distribution]`.

## Morphology clustering (hardened)

- Stability-selected k: **6** `[src: clustering.k_selection.chosen_k]`, silhouette=0.148 `[src: clustering.hardened.internal.silhouette]`.
- Mean membership confidence: 0.728 `[src: clustering.hardened.membership_confidence_mean]`.
- Agreement (ARI) of k=4 solution with published clusters: 0.499 `[src: clustering.k4_sensitivity.agreement_with_published_cluster.adjusted_rand]`.
- Legacy circular selection union size (optimism reference): 30 `[src: clustering.legacy_circular_selection.n_selected_union]`.

## Genomic / clinical associations (patient-aware, BH-FDR)

- Total association tests: 56 `[src: associations.n_tests_total]`; significant raw p<0.05: 2 `[src: associations.n_significant_raw]`; surviving BH-FDR: 0 `[src: associations.n_significant_fdr]`.
- Prespecified `TP53`: raw p=0.365 `[src: associations.prespecified.0.raw_p]`, q=0.939 `[src: associations.prespecified.0.bh_q]`, Cramer's V=0.557 `[src: associations.prespecified.0.cramers_v]`.
- Prespecified `PIK3CA`: raw p=0.501 `[src: associations.prespecified.1.raw_p]`, q=0.939 `[src: associations.prespecified.1.bh_q]`, Cramer's V=0.707 `[src: associations.prespecified.1.cramers_v]`.
- Prespecified `chr10_del`: raw p=1.000 `[src: associations.prespecified.2.raw_p]`, q=1.000 `[src: associations.prespecified.2.bh_q]`, Cramer's V=0.000 `[src: associations.prespecified.2.cramers_v]`.

## MRI radiomics -> cluster prediction (LOPO nested CV)

- Observations / subjects: 38 `[src: radiomics.dataset_meta.n_observations]` / 18 `[src: radiomics.dataset_meta.n_subjects]`.
- Subjects with conflicting cluster labels across slides: 14 `[src: radiomics.dataset_meta.subjects_with_conflicting_cluster]`.
- ET (observation) balanced accuracy: 0.247 `[src: radiomics.primary_ci.0.point]`, 95% CI [0.131, 0.362] `[src: radiomics.primary_ci.0.ci]`.
- ET (patient) balanced accuracy: 0.378 `[src: radiomics.primary_ci.1.point]`, 95% CI [0.108, 0.649] `[src: radiomics.primary_ci.1.ci]`.
- ET permutation p (primary): 0.373 `[src: radiomics.permutation.0.perm_p_value]` (observed 0.247 vs null mean 0.216).

## Provenance

- All values resolve to `reports/manuscript/FINAL_RUN_SUMMARY.json`. A test (`tests/unit/test_results_provenance.py`) fails if any bracketed source annotation is unresolvable.

# Claim Recommendations

Each manuscript claim is categorised **Supported**, **Requires qualification**,
**Changed after correction**, or **Should be removed/reframed**, with the evidence
source. Final numbers are in `RESULTS_FROM_CODE.md` (all traceable to
`FINAL_RUN_SUMMARY.json`). This mapping mirrors
`reports/audit/MANUSCRIPT_CLAIMS_AUDIT.tsv`.

## Supported (as stated, or with exact denominators)

- **72 nuclear features** across intensity/morphometry/texture/gradient/Fourier
  descriptors. *(cohort_flow.json; feature_dictionary.tsv.)*
- **69 H&E slides** enter the morphology analysis; **CaPTk radiomics** cover
  T1/T2/T1GD/FLAIR × ET/NC/ED. *(cohort_flow.json; radiomics_inventory.)*
- **38 image/cluster observations from 18 patients** — reconstructed exactly, cluster
  distribution 1:5, 2:14, 3:13, 4:6. *(radiomics.json dataset_meta.)*
- HistoParser is an **integrated, interpretable, reproducible, patient-aware**
  workflow bridging pathology, genomics, and MRI. *(the codebase itself.)*

## Requires qualification

- **"34 patients."** True only under the legacy `PatientID`; the sample-embedded
  identity gives 25. State the count only after author confirmation and report the
  grouping used. *(cohort_flow.json patient_grouping_counts; audit issue 13.)*
- **"Four morphology clusters."** The published 4-cluster solution is reproducible
  *from the circularly-selected features* with the 0.39 cut, but on the
  cluster-independent 72-feature matrix the stability rule selects a different k and
  the 0.39 cut yields a different cluster count; per-cluster Jaccard stability is
  modest. Present k=4 as one (labelled) solution among a stability analysis, not as
  the uniquely-correct number. *(clustering.json.)*
- **"Ten 1024² patches per slide."** True for 70/71 slides; one slide has 20 and one
  lacks a mean-feature file. Report exact denominators. *(sampling inventory.)*
- **MRI→cluster predictability.** Report with patient-level CIs and the permutation
  null; do not state that MRI "predicts" morphology cluster if the primary model does
  not significantly exceed the permutation null (see below). *(radiomics.json.)*

## Changed after correction

- **28-feature ANOVA/MI/RF union.** The selection is **circular** (features chosen to
  reproduce KMeans pseudo-labels); the regenerated union size is close to the
  reported value but must be labelled exploratory/optimistic, and cannot be cited as
  evidence of cluster validity. *(clustering.json legacy_circular_selection.)*
- **Genomic/clinical associations (chr10 deletion, PIK3CA, TP53).** Under
  patient-aware exact tests with BH-FDR, historically "significant" (p<0.05)
  associations **do not survive FDR** in the corrected analysis; report raw p, q,
  Cramér's V, and CIs, and state explicitly which do not survive correction.
  *(associations_full.tsv; associations.json.)*
- **Legacy 0.39 Ward cut.** Retained only as a sensitivity analysis; the primary
  k follows a prespecified stability rule. *(clustering.json.)*
- **Radiomics feature set / "15 features per region".** Replaced by fold-wise
  selection frequencies (no defensible single global top-15). *(radiomics_selection_frequency.tsv.)*

## Should be removed or reframed

- **"Leave-one-person-out validation" as originally implied.** No LOPO/CV code exists
  in the repository (audit issue 11); the manuscript's LOPO result is not reproducible
  from the released code. A correct LOPO nested CV is now implemented — cite *that*,
  with its (cautious) performance, CIs, and permutation p-values, rather than the
  original unverifiable claim.
- **"Merging clusters 1 and 4" as biologically validated.** The merge improves
  3-class prediction but was not derived from an a-priori biological rationale in the
  code; label it exploratory/performance-driven unless such a rationale is supplied.
  *(radiomics.json class_scheme_sensitivity.)*
- **Any claim that HistoParser out-performs specialized segmentation/feature tools.**
  Not supported by this evidence; reframe as component-matched comparison and
  workflow-level value. *(SOFTWARE_COMPARISON.md; comparator_status.tsv.)*
- **Any "accuracy" claim for tissue masking or segmentation.** No ground-truth
  annotations exist here; report method **agreement** only, or obtain annotations.
  *(tissue_rule_agreement.json; MISSING_INPUTS.md.)*

## Net recommendation

Position HistoParser as *"an open, interpretable, reproducible, patient-aware
multimodal workflow that derives quantitative pathology phenotypes, tests their
biological relevance with proper multiplicity control, and evaluates — cautiously,
given n=18 — whether they are inferable from MRI."* This is fully supported by the
regenerated evidence; stronger claims are not.

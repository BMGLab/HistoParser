# Reproducibility Checklist

| Item | Status | Where |
|---|---|---|
| Code is packaged and installable | ✅ | `pyproject.toml`, `pip install -e .` |
| Deterministic seeds (Python/NumPy/sklearn) set and recorded | ✅ | `configs/*.yaml` `params.seeds`; `provenance.set_all_seeds` |
| Every run records git SHA, config hash, package versions, hardware, timings, seeds | ✅ | `reports/metrics/provenance_*.json` (via `provenance.py`) |
| Machine-readable metrics are the source of truth for all numbers | ✅ | `reports/metrics/*.json`, `reports/tables/*.tsv` |
| Manuscript numbers are loaded programmatically, with source keys | ✅ | `RESULTS_FROM_CODE.md` + `FINAL_RUN_SUMMARY.json`; test enforces it |
| Preregistration written before viewing comparative results | ✅ | `benchmarks/preregistration.yaml` |
| Patient-aware validation (no leakage) | ✅ | `LeaveOneGroupOut` on subject; in-fold transforms only |
| Leakage/grouping unit tests | ✅ | `tests/unit/test_nested_cv_leakage.py` |
| Label-shuffle regression (performance → chance) | ✅ | `tests/unit/test_nested_cv_leakage.py::test_label_shuffle_collapses_performance` |
| Exact denominators in every table | ✅ | counts carried in metrics; provenance test checks cluster sum = n_slides |
| Undefined CIs reported as NA with reason (never 0) | ✅ | `predictive_metrics._safe_auroc`, `bootstrap_ci_subjects` |
| Multiple-comparison correction (BH-FDR) | ✅ | `associations.bh_fdr`, applied per family |
| Effect sizes + CIs, not only p-values | ✅ | Cramér's V + bootstrap CI; odds ratios for 2×2 |
| Exact/Monte-Carlo tests for sparse tables | ✅ | Fisher (2×2) / Monte-Carlo permutation (R×C) |
| Resumable, dependency-tracked workflow | ✅ | `workflow/Snakefile` + local profile |
| CI runs lint + tests + smoke without large data | ✅ | `.github/workflows/ci.yml` |
| Smoke pipeline completes on tiny/synthetic data | ✅ | `make smoke`, `tests/integration/` |
| Intermediate storage schema/units documented | ✅ | `pathology/features.py` feature dictionary; schemas.py |
| No raw WSIs / patient exports committed | ✅ | `.gitignore`; only manifests/tables kept |
| Every exclusion/failure recorded, nothing dropped silently | ✅ | `reports/metrics/failures.json`, comparator status TSV, sampling ledger |
| Bootstrap ≥2000 for final descriptive estimates | ✅ (config) | `bootstrap_radiomics: 2000`, `bootstrap_assoc` |
| Permutations ≥1000 for final primary predictive test | ✅ (config) | `permutations: 1000` in `hardened_primary.yaml` |
| License present | ❌ | pending author decision (`LICENSE_DECISION.md`) |
| Ground-truth-based accuracy for tissue/segmentation | ❌ | no annotations; agreement-only (documented) |
| Comparators executed | ⚠️ partial | RGB-vs-Otsu run; others = explicit failure records |
| External-cohort validation | ❌ | not run; access/metadata barrier documented |

Legend: ✅ done · ⚠️ partial with documentation · ❌ blocked (documented, not hidden).

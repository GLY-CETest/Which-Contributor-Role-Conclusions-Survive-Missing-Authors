# Manuscript result map

Use semantic result names as the stable mapping if figure/table numbers change.
`run_all.py` produces a report listing the calculations and comparisons actually
executed. Historical expected tables are not evidence of a new calculation.

| Manuscript evidence | Reproduction entry point / input | Output or comparison |
| --- | --- | --- |
| 13,501 → 4,389 → 4,345 → 2,423 qualification and final states | Frozen core plus developer substrate | `outputs/summaries/`; `outputs/diagnostics/selection_gate_summary.csv` |
| Initial A-primary migration, 2,038 cases; initial vs revised interpretation | Frozen initial fields and revised outputs | `outputs/summaries/`; historical `expected/population/A_primary_migration.csv` |
| Composite rank correlations, n=4,345 | Frozen initial composite and B–F composite | `outputs/summaries/` |
| Blind system–reviewer comparison, 72 cases | `src/deep_review_metrics_diagnostics.py`, valid Phase 1 coded vectors | `metrics_label_counts.csv`, `metrics_function_alignment.csv`, `metrics_case_decomposition.csv` |
| Human–human agreement, sufficiency κ, persistence association | `src/reproduce_summaries.py` | `outputs/summaries/`; historical original intervals remain separate |
| Sufficient-only versus sufficient+partial; Fisher and risk difference | `src/deep_review_metrics_diagnostics.py` | `metrics_sufficiency.csv` |
| All 72 raw scores versus 39 reportable cases; paired/fixed-stratum intervals | Same metric script | `metrics_persistence.csv`, `metrics_strata.csv` |
| Selected S versus eligible E; 42 supported omissions in 28 cases | `src/deep_review_selection_diagnostics.py` | `selection_holdout_metrics.csv`, `selection_omission_attribution.csv`, `selection_omission_flag_patterns.csv` |
| Coverage and matched shared-gate checks | Same selection script | `selection_coverage.csv`, `selection_gate_definition_differences.csv` |
| 28 threshold scenarios; 4 study-frame variants; 8 holdout comparison rows; 18 proxy model rows | `src/complete_reviewer_diagnostics.py` | Four numerical tables beginning `threshold_sensitivity_extended` and `architecture_ablation_*` |
| Threshold provenance and sampling frame | Documentary tables retained in the same script | `threshold_provenance.csv`, `sampling_frame_audit.csv`; documentary, not new empirical validation |
| Revealed-output Phase 2 secondary support | `src/reproduce_summaries.py` and `data/phase2_revealed_coded.csv` | `outputs/summaries/`; original intervals in historical reference |
| Initial Study 1 expert diagnosis and uncertainty | Historical archive extracts | `expected/historical/study1/`; not complete case-level reproduction |
| Figures 3–7 | Existing Matplotlib scripts with preserved plot tables | `outputs/figures/figure3_ipm` through `figure7_ipm`, PDF/PNG |
| Supplementary Figures S1/S2 | Retained Stage 4 aggregate tables | `outputs/figures/figureE1` and `figureE2`, PDF/PNG; legacy E filenames retained |
| Figures 1/2 | Conceptual drawings | Manuscript versions left unchanged; no statistical regeneration |

All September selection, matched-gate, expanded architecture, and uncertainty
analyses remain post-hoc diagnostics. Their availability does not upgrade them
to preregistered tests, independently collected observations, or causal evidence.

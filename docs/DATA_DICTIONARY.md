# Data dictionary and coding conventions

All analytical CSVs are UTF-8 with an optional BOM and have a header. They are
machine-readable research tables, not formatted spreadsheets. Read numeric
fields explicitly as numbers. Empty strings in reportable outputs and primary
labels represent unavailable/not-applicable outputs; do not replace them with
zero. Original frozen numeric strings are preserved to avoid rounding changes.

`data/INPUT_MANIFEST.json` is the exact table-level schema: each logical input
records its path, checksum, row count, and ordered field names. The vocabulary
below explains the families of fields without relabeling the historical schema.

## Developer table and derived results

| Field or family | Meaning and use |
| --- | --- |
| `canonical_developer_id` | Random package-specific developer token; compatibility name only. Join key, not an original canonical identifier. |
| `bot_flag`, `G5_bot_flag` | Retained automation flags. Frozen code determines accepted true/false encodings; bot actors do not receive human functional interpretations. |
| `total_events`, `complete_events`, `partial_events` | Frozen attributed event counts and recorded completeness counts. Not raw event records. |
| `project_count` | Number of recorded projects/scopes for that developer in the study frame. |
| `active_months`, `distinct_event_dates`, `presence_span_days` | Frozen temporal counts and span in days. No individual timestamps are distributed. |
| `activity_intensity_v1` | Archived activity-intensity comparator. This candidate does not regenerate its upstream normalization. |
| `A_score_v2` | Retained normalized temporal-persistence score. Used as PersistenceScore in the revised architecture. |
| `B_score_v2`–`F_score_v2` | Retained normalized functional scores: issue response, gatekeeping, delivery closure, institutional maintenance, ecosystem bridging. |
| `CoreGCS_v2` | Initial equal-weight A–F composite. FunctionalGCS averages B–F only. |
| `G1_norm_v2`–`G4_norm_v2` | Archived normalized contextual diagnostics. Preserved for provenance, not inputs to revised functional membership. |
| `H1_evidence_coverage` | Retained coverage component, bounded in [0,1]. |
| `H2_cross_source_consistency` | Retained consistency component, bounded in [0,1]. |
| `H3_critical_gap_rate` | Retained critical-gap component; the geometric formula uses 1−H3. |
| `H4_contextual_fit` | Retained contextual-fit component, bounded in [0,1]. |
| `H5_identity_resolution_reliability` | Retained attribution-reliability component; not an independently measured identity precision. |
| `CONF_base_geometric`, `CONF_v2`, `CONF_v2_2_final` | Historical evidence-condition variants. Preserve their distinct source fields; do not assume all are interchangeable. |
| `A_gate`–`F_gate` | Archived semantic/direct-evidence decisions, encoded 0/1. B–F gates are accepted as frozen inputs, not reconstructed from counts. |
| `B_direct_event_count`, `B_distinct_issue_count` | Necessary count evidence for issue response; ≥3 events and ≥2 issues in the frozen rule description. |
| `C_direct_event_count`, `C_distinct_mr_count` | Review/gatekeeping counts; ≥2 events and ≥2 merge requests. |
| `D_direct_event_count`, `D_distinct_object_count` | Delivery-closure count evidence; ≥2 events and ≥2 objects. |
| `E_direct_event_count`, `E_distinct_object_count` | Institutional-maintenance count evidence; ≥2 events and ≥2 objects. |
| `F_direct_event_count`, `F_distinct_bridge_count` | Bridge count evidence; ≥2 events, ≥2 bridge objects, and ≥2 projects. |
| `primary_profile_*`, `profile_*`, `eligible_profile_dimensions_v2_2` | Preserved initial-profile outputs and margins. `_v2_2` fields identify the retained initial comparison. |
| `general_evidence_gate_v2_2`, `formal_confidence_gate_v2_2`, `AdjGCS_*` | Preserved initial-gate and adjusted-composite fields. Their historical names do not imply probability calibration. |
| `general_evidence_gate_ebce_ft` | Revised general qualification: non-bot, minimum counts/dates, and H5 threshold. |
| `CONF_recomputed_ebce_ft` | Geometric mean of H1, H2, 1−H3, H4, H5. An evidence-condition factor, not a correctness probability. |
| `formal_evidence_condition_gate_ebce_ft` | General gate plus CONF ≥0.40. `formal` is a compatibility label for evidence qualification, not formal authority. |
| `B_gate_frozen_ebce_ft`–`F_gate_frozen_ebce_ft` | Retained functional-gate decisions, copied into the revised output. |
| `eligible_function_dimensions_ebce_ft` | Eligible set E: shared gates, frozen functional gate and functional score ≥0.30. Semicolon-separated B–F symbols. |
| `functional_membership_dimensions_ebce_ft` | Selected set S: members of E within 0.07 of the highest eligible score. |
| `primary_function_dimension_ebce_ft`, `functional_profile_*_ebce_ft` | Primary function, display label, status, and top-two eligible-score margin. Ties follow B,C,D,E,F. |
| `FunctionalGCS_ebce_ft`, `AdjFunctionalGCS_ebce_ft` | B–F mean and its product with CONF. Descriptive composites, not latent contribution estimates. |
| `*_formal_report_ebce_ft` | Qualified-only composite outputs; blank when not qualified. |
| `PersistenceScore_ebce_ft` | Raw stored A score, available for the retained diagnostic comparison even when temporal reporting is withheld. |
| `temporal_evidence_gate_ebce_ft` | At least 3 active months, 60 days of span, and 5 events. |
| `persistence_reportability_status_ebce_ft`, `persistence_reportability_reason_ebce_ft` | Distinguish reportable, insufficient temporal, insufficient general/qualification, and bot states. The reason preserves general-versus-CONF failure. |
| `PersistenceScore_reported_ebce_ft` | Qualified and temporally reportable score; otherwise blank, not zero. |

## Review tables

- `case_id`: replacement C001–C072 token; distinct from developer tokens.
- `A_*`, `B_*`: Reviewer A/B, not construct dimensions A/B.
- `A_set`, `B_set`: only functions marked `Supported`, semicolon-separated.
- `A_primary`, `B_primary`: original coded primary interpretation.
- `A_suff`, `B_suff`: `Sufficient`, `Partially sufficient`, or `Insufficient`.
  The original binary comparison combines the first two; the strict sensitivity
  keeps only `Sufficient`. Both are reported, without replacing the three-level coding.
- `*_persistence_rating`, `*_quality`, `*_confidence`: retained 1–5 response scales.
  Evidence-quality and reviewer-confidence ratings are not the system CONF field.
- `selection_stratum` / `_selection_stratum`: retained frozen stratum, not a
  random sample weight or a population-frequency estimate.
- `phase1_function_judgments.csv`: one case × reviewer × function per row. Four
  retained states: `Supported`, `Unclear`, `Not supported`, `Unable to judge`.
  Membership in the Supported-only set can be independently checked from this table.
- `phase2_revealed_coded.csv`: reviewer coding after outputs were revealed.
  Support, corrected sets, and corrected primary interpretations are secondary
  measures. They must not replace Phase 1 labels.

## Proxy fields and fixed folds

The developer-level proxy table includes seven recorded counts, not new external
gold-standard judgments. Positives are defined by:

1. Same-platform operational proxy: any of `reviewer_proxy_count`,
   `maintainer_like_proxy_count`, `release_manager_proxy_count`,
   `owner_codeowner_artifact_proxy_count`, `institutional_proxy_count`,
   `ecosystem_bridge_proxy_count` greater than zero.
2. Reviewer-action proxy: `reviewer_proxy_count > 0`.
3. OSS core-milestone proxy: `oss_core_milestone_proxy_count > 0`.

In the fixed-fold file, `outcome` is the retained binary endpoint, `fold` is 0–9,
and `model = M2 Activity breadth` identifies the historical assignment source.
The new diagnostic models reuse those assignments; they do not regenerate folds
from replacement IDs. Platform reviewer actions refer to developer activity,
not the two human reviewers of this study.

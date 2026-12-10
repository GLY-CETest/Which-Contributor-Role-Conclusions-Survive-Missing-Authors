# Complete results and evidence catalog

This catalog connects the ESE manuscript to full result lists and retained certificates. It consolidates details migrated from former Appendices A, D, and E. Reading these materials does not require rerunning experiments. Scientific values retain their original domains, units and execution scopes; migration checks are not new raw-graph experiments.

The [RQ1–RQ4 evidence map](rq-evidence-map.md) relates these files to the current result subsections, Tables 7–14, Figures 3–4 and Appendices A–C, and identifies the appropriate checker and its scope for each branch.

## npm minimum majority-loss budgets

The [complete 44-row reading table](data/majority-loss-budgets.md), [CSV with evidence pointers](data/majority-loss-budgets.csv), and [project key](data/project-key.csv) replace the manuscript's former complete appendix table. The authoritative saved result remains [CURRENT_MINIMUM_BUDGETS_44.json](../observed_run/majority/current/CURRENT_MINIMUM_BUDGETS_44.json).

| Field | Meaning |
|---|---|
| `model`, `project_id`, `repository` | R/T/P interpretation and pinned project identity; 44 pairs cover 15 distinct repositories |
| `D0` | Anchor single-role count minus multiple-role count |
| `k` | Minimum number of internally assigned missing objects needed for $D\leq0$, including a tie |
| `final_D` | Margin of the complete attaining assignment |
| `N0` | Nonempty anchor denominator, unchanged by the attaining assignment |
| `missing_objects` | Total eligible missing objects in that graph |
| `construction_type` | 39 direct constructions or five matching additions; mutually exclusive attribution |
| `graph_file`, `graph_sha256` | Exact input graph identity; graph bytes are obtained separately from pins |
| `assignment_ref`, `assignment_pointer` | Complete assignment file and JSON pointer |
| `certificate_ref` | Container retaining the complete witness and its recorded metadata |
| `verification_record_ref`, `verification_record_pointer` | Saved check file and exact record pointer |
| `checker_ref` | Source of the corresponding checker; see the reproduction guide for its staged execution context |
| `source_result_ref`, `source_result_pointer` | Exact row in the authoritative 44-pair result |

All 44 pairs attain $k=\lceil D_0/2\rceil$ and $D=D_0-2k\leq0$. The interpretation split is R/T/P = 14/15/15. The five matching additions are R73, T29, T66, T73, and P73. R's A-to-Z-List has a constant-tie anchor and is excluded from this positive-anchor target; its T/P counterparts are included. Minimizing the threshold-crossing budget does not mean minimizing the resulting numerical margin.

The 35 original pruned witnesses and four direct addendum constructions remain at their historical paths. Their evidence is separate from the five later matching additions. [budget-migration-check.json](data/budget-migration-check.json) records comparison of every original LaTeX table row with current result data, and record-level checks of assignment sizes, internal budgets, recipient distinctness and saved checks. [build_budget_catalog.py](data/build_budget_catalog.py) regenerates both views from those records; `--check` verifies the distributed views without modifying them.

## Other original-npm outputs

| Query or analysis | Complete result / evidence location | Interpretation |
|---|---|---|
| Pooled top-three separation (RQ1a; Table 7 and Appendix C.1/Table C2) | [Per-project decomposition and checks](../observed_run/majority/historical/fresh/baseline_TP/WEAKEST_DECOMPOSITION_VERIFICATION.json), [leading-versus-outsider comparisons](../observed_run/majority/historical/fresh/tables/ranking_outsider_pairs.csv), [global object identity receipt](../observed_run/identity/RECEIPT.json) | Project-specific caps are taken before pooling; negative project gaps remain. The shared ordered top three do not imply that every project has that ranking. |
| Published adjacent top-ten states (RQ1a; Table 8) | Final adjacent-state files [R](../observed_run/ranking/CURRENT_R_ADJACENT_NINE.json), [T](../observed_run/ranking/CURRENT_T_ADJACENT_NINE.json), [P](../observed_run/ranking/CURRENT_P_ADJACENT_NINE.json); [ranking extension receipt](../observed_run/ranking/RANKING_EXTENSION_RECEIPT.json) | Different counterexample rows can use different complete assignments. Anchor differences, proved invariance, variability/countermodels and unresolved comparisons are not interchangeable. |
| All 300 project-model majority answers | [CURRENT_MAJORITY_300.json](../observed_run/majority/current/CURRENT_MAJORITY_300.json) and [current replay receipt](../observed_run/majority/current/CURRENT_REPLAY_RECEIPT.json) | R 70/14/16; T and P 70/15/15, in always-majority / variable / always-nonmajority order; none unresolved |
| Candidate reconstruction | [16-row matrix](../observed_run/majority/historical/fresh/candidates/candidate_factor_matrix.csv), [19,200 quantity rows](../observed_run/majority/historical/fresh/candidates/variant_comparisons.csv), [1,600 histogram rows](../observed_run/majority/historical/fresh/candidates/variant_groups.csv), [replay record](../observed_run/majority/historical/fresh/candidates/CANDIDATE_REPLAY.json) | Post-hoc candidate compatibility, not original extractor recovery |
| R exact REP/COM maximum | [complete assignments](../observed_run/exact_R/complete_author_assignments.json), [matching/cover certificates](../observed_run/exact_R/matching_vertex_cover_certificates.json) | Maximum is −18; no claim of a complete attainable interval |
| T/P exact REP/COM maxima | [selected complete assignments](../observed_run/exact_TP/selected_complete_author_assignments.json), [all branch assignments](../observed_run/exact_TP/all_branch_author_assignments.json), [matching/cover certificates](../observed_run/exact_TP/all_matching_cover_certificates.json) | T/P maxima −326/−295; T's 37 two-Comment alternatives plus nonselection require 38 covered branches |
| REP/COM family sizes, coverage and independent checks (RQ2c; Appendix C.3) | Builder summaries [R](../observed_run/exact_R/builder_summary.json), [T/P](../observed_run/exact_TP/builder_summary.json); independent checks [R](../observed_run/exact_R_check/independent_verification_summary.json), [T/P](../observed_run/exact_TP_check/independent_verification_summary.json), [all T/P branches](../observed_run/exact_TP_check/independent_all_branch_verification.json) | R/T/P have 423,520/418,759/418,863 singleton edges; T additionally has 37 two-Comment alternatives. Constructor summaries are provisional until verified. T's stored 137 per-graph branches comprise 38 in the affected graph and one in each of the other 99. |
| DEV–MER versus all-six (RQ1a; Appendix C.5) | R [summary](../observed_run/remaining_rank/SUMMARY.json), [certificate](../observed_run/remaining_rank/CERTIFICATE.json), [independent check](../observed_run/remaining_rank_check/VERIFICATION.json); T/P [summary](../observed_run/tp_remaining_order/SUMMARY.json), [certificate](../observed_run/tp_remaining_order/CERTIFICATE.json), [check](../observed_run/tp_remaining_order_check/VERIFICATION.json), [promotion](../observed_run/ranking/TP_RESOURCE_PROMOTION.json) | For all-six minus DEV–MER, R has attained −54 and safe upper −45, not an exact maximum. T's verified upper −93 certifies the order; P upper +10 remains unresolved. These resource arguments do not use the REP/COM bundle theorem. |
| Fourth/fifth minimum budgets and Commit-only restriction | [budget results directory](../revision_validation/domain_sensitivity/budget/results/), [dedicated checker](../revision_validation/domain_sensitivity/budget/check_ranking_budget.py) | 802 tie / 803 reversal under R; Commit-only maximum difference −85 is a separate restricted-domain result |
| Expanded population | [population directory](../revision_validation/domain_sensitivity/population/) | New accounts receive existing missing objects only; DEV-only fourth is attainable, not guaranteed |
| Finite shared-object conflict checks | [bundle-overlap results](../revision_validation/bundle_overlap/run/) | Finite fixtures using the retained evaluator/compiler; no natural-sample frequency or independent general proof |
| Dedicated-noncoding and DEV/REP-CHE 293/294 | [complete supplementary analysis](supplementary-analysis.md) | Definitions, assumptions, derivations, complete results and saved evidence; no new top-level RQ |

Older intermediate majority files contain 39 minimum-budget certificates and may retain an unresolved R73. Use the current 44-pair and 300-query files for the reported final results; historical records remain provenance and are not silently rewritten.

The current RQ map links the [top-three checker source](../science/reference/baseline/ebce_next_20261010/ranking_sensitivity/independent/verify_weakest_decomposition.py), [R resource checker](../science/remaining_rank/verify.py), and [T/P resource checker](../science/tp_remaining_order/verify.py) directly. Their staged execution context is supplied by [reproduction.md](reproduction.md); a source link is not a standalone root-level command or evidence that a new check was run. The distinction between producer-pending and independently promoted T resource results is documented in [historical-archive notes](historical-archives.md).

## Additional natural-missingness and controlled-masking results

The complete merged result index is [additional/results/final_classifications.csv](../additional/results/final_classifications.csv). Its `merged_final_classification` column is authoritative for final classification, rather than any single bound layer's label. An unresolved bound can coexist with two complete opposite-answer assignments establishing `variable`.

Each row identifies `case_id`, `scenario`, `model` and `query`. The evidence columns are `L1_bound_classification`, `oracle_evidence_classification`, `bundle_bound_classification`, `both_answers_witnessed` and `merged_final_classification`. The `evidence_file` is relative to the `additional/` root and points into `replay/cases/`. See [additional README](../additional/README.md) and [final-classification checker](../additional/tools/check_final_classifications.py) for the merge rule.

The full source-specific records and scenario accounting remain in:

- [N records](../additional/reference/results/N_records.json) and [N summary](../additional/reference/results/N_summary.json).
- [C query-evidence rows](../additional/reference/results/C_query_evidence_rows.csv) and [C summary](../additional/reference/results/C_summary.json).
- [Reference-replay certificate summary](../additional/results/certificate_summary.json), [comparison record](../additional/results/comparison.json), and [final index verification](../additional/results/VERIFICATION.json).
- [Complete replay cases](../additional/replay/cases/), indexed by `case_id`; no need to search every certificate manually.

### Units, populations and applicability

| Quantity | N: natural missingness | C: controlled masking |
|---|---:|---:|
| Distinct repositories | 61 | Same 61 in each of six scenarios |
| Repository-model cases | 183 | 1,098 |
| Repository-scenario masks | Not applicable | 366 |
| Query slots (three per case) | 549 | 3,294 |
| Final universal / variable / unresolved | 477 / 30 / 42 | 2,356 / 239 / 699 |
| Applicable REP/COM slots | 165 | 990 |
| REP/COM slots outside the typed/bundle scope | 18 | 108 |
| Other query slots outside typed/bundle query scope | 366 | 2,196 |

The 35 naturally missing repositories yield 315 query slots, with 243/30/42 universal/variable/unresolved answers. The 26 zero-missingness repositories contribute 234 universal slots. Typed/bundle methods admit 55 repositories (51 from 1Hive/pollen and four from sourcecred/cred); six with fixed multi-author objects are outside their scope and retain L0/L1 results. The zero-missingness split is 23 applicable / three outside-scope repositories (69/nine REP/COM slots); the positive-missingness split is 32/three (96/nine slots). Both sources contain repositories outside the typed/bundle scope, so these subsets do not establish full-source pooled bundle conclusions. The frozen records' `pending_review` status denotes this applicability gate here, not a final query classification.

Every C scenario retains the same applicability gate and the original natural-missingness strata. C-object has 11 repositories per scenario with no newly masked object; C-pair has 30. Zero-selection repositories are retained. N and C share topologies and may share objects; their repeated slots are not independent natural samples. The two 5% schemes use different selection units and do not constitute equal-object-budget causal comparisons.

### Evidence increments and exact endpoints

Figure 4 (`fig:evidence-attribution`) shows final classification attribution for the 315 positive-natural-missingness slots and the 3,294 repeated masked slots. The 234 zero-missingness natural slots remain in the full census in Table 12 (`tab:additional-census`). Endpoint-only additions and numerical tightening are separate measures reported in the text of §§5.4.1–5.4.2 and below; they are not additional segments in Figure 4.

| Evidence contribution | N | C |
|---|---:|---:|
| L0 universal answers | 271 = 234 zero-missing + 37 positive-missing | 786 |
| L1 additional universal answers | 206 = 40 true + 166 false | 1,570 |
| L1 further intervals tightened without classification change | 109 | 995 |
| First variable answers from exhaustive enumeration beyond bounds | 17 | 57 |
| New endpoint attestations from bundle/matching, beyond same-view enumeration and anchor evidence | 21 = 13 first variable + 8 endpoint-only | 293 = 182 first variable + 111 endpoint-only |
| Typed upper-bound tightenings | No new classification or upper-bound tightening | 5, no new universal classification |
| Bundle upper-bound tightenings | No separate new classification attributed | 4, no new universal classification |

The 21 N endpoint additions occur in seven 1Hive/pollen repositories under all three interpretations. The 13 variable additions occur in six of those repositories, distributed R/T/P = 1/6/6. Sourcecred contributes no bundle-layer endpoint or variability increment. Of all 165 exact applicable N maxima, 117 were already established by exhaustive enumeration, 27 by the anchor without enumeration, and 21 gained bundle endpoint evidence.

All 990 applicable C bundle maxima are exact, but this layer optimizes only the maximum COM-only-minus-REP-only count difference. It does not establish a lower endpoint or full interval. The 182 and 111 C groups are mutually exclusive; upper-bound tightening is a separate, potentially overlapping dimension, not an additional group to sum with 293. Three of the 111 endpoint-only additions also tighten a bound. A universally false strict query can include ties and is not a count of strict reversals.

Of the 239 variable C query slots, 131 correspond to already-variable N queries, 107 to invariant N queries, and one to an unresolved N query. This is a descriptive correspondence only; N certificates are not imported into the C incremental-evidence calculation.

Enumeration traverses a complete declared domain only when its size is at most 200,000. It completes 396 C repository-model-scenario domains; 702 exceed the fixed threshold and are not applicable for enumeration. Their slices are retained for sound bounds and applicable bundle methods. Exceeding this gate is distinct from timeout, method pending and final query unresolved.

### Structural coverage

| Property of applicable positive-bundle families | N model slots | C model-scenario slots |
|---|---:|---:|
| Nonempty families | 39 (13 repositories) | 320 |
| Empty families | 126 (42 repositories) | 670 |
| Candidate objects shared by different recipients | 30 (10 repositories) | 215 |
| Matching cannot serve all positive-candidate recipients simultaneously | 15 (five repositories) | 14 |
| Certificates terminating at root singleton leaves | All 165 | All 990 |

The observed N/C inclusion-minimal positive bundles are singletons; shared-object competition does not imply non-singleton bundle coverage. Original npm T's two-Comment branches and the constructed conflict fixtures are separate evidence.

For masks, input-domain checks, certificate verification, enumeration completeness checks and actual execution limits, see [input contract](input-contract.md), [masking protocol](masking-protocol.md), [verification](verification.md), and [execution scope](execution-scope.md). Independent replay of saved endpoints is not a second full-domain enumeration. Retained costs are execution records, not performance superiority evidence.

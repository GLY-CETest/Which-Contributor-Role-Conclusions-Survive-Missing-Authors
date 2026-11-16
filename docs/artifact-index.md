# ESE artifact index

Snapshot: `ese-appendix-2026-11-16`. The npm component is at the repository root; commands copied from a combined package using `original/` must omit that prefix here. Displayed root paths identify repository locations; Markdown links resolve from this document. The new ESE release inventory is `ESE_RELEASE_MANIFEST.json`; historical manifests retain their original scope.

Start with the [RQ1–RQ4 evidence map](rq-evidence-map.md) for the current manuscript's analysis branches, section/table labels, direct certificates, checker entry points and limits. The [results catalog](results-catalog.md) supplies complete tables and accounting. Older manuscript numbers in `CLAIM_MAP.md` and frozen documentation are historical; see [historical-archive notes](historical-archives.md).

## Evidence map

| Component or question | Entry point | What it contains |
|---|---|---|
| Current RQ1–RQ4 and Appendices A–C | [rq-evidence-map.md](rq-evidence-map.md) | All eight lettered RQ1–RQ3 branches and three RQ4 result branches; direct result, checking and proof boundaries. |
| Published-npm study | [observed_run/](../observed_run/), [CLAIM_MAP.md](../CLAIM_MAP.md) | Retained pipeline results and historical claim-to-evidence map; old paper numbering is historical. |
| Current npm result navigation | [results-catalog.md](results-catalog.md) | Majority budgets, ranking, non-coding, sensitivity and supplementary accounting. |
| RQ1a: top-three and lower adjacent rankings | [project decomposition](../observed_run/majority/historical/fresh/baseline_TP/WEAKEST_DECOMPOSITION_VERIFICATION.json), [outsider comparisons](../observed_run/majority/historical/fresh/tables/ranking_outsider_pairs.csv), [R](../observed_run/ranking/CURRENT_R_ADJACENT_NINE.json), [T](../observed_run/ranking/CURRENT_T_ADJACENT_NINE.json), [P](../observed_run/ranking/CURRENT_P_ADJACENT_NINE.json) | Current guarantees, separate countermodels and unresolved relations; retains per-project caps and negative project gaps. |
| Appendix C.5: DEV–MER/all-six resource certificates | R [summary](../observed_run/remaining_rank/SUMMARY.json)/[check](../observed_run/remaining_rank_check/VERIFICATION.json); T/P [summary](../observed_run/tp_remaining_order/SUMMARY.json)/[check](../observed_run/tp_remaining_order_check/VERIFICATION.json)/[promotion](../observed_run/ranking/TP_RESOURCE_PROMOTION.json) | R nonsharp bracket −54 to −45; T certified upper bound −93; P upper +10 remains unresolved. Direct certificates and checker sources are in the RQ map. |
| Exact fourth/fifth tie and reversal budgets | [budget/results/](../revision_validation/domain_sensitivity/budget/results/) | Complete assignments and certificates for 802/803; separate from the historical 808 construction. |
| New-account sensitivity | [population/results/](../revision_validation/domain_sensitivity/population/results/) | Results under the explicitly extended author and counting populations. |
| Synthetic overlap validation | [bundle_overlap/run/](../revision_validation/bundle_overlap/run/) | The separate 646-graph finite construction and attaining assignments. |
| Fixed N/C protocol | [parameters.json](../additional/reference/protocol/parameters.json), [cases.json](../additional/reference/protocol/cases.json), [admission.json](../additional/reference/protocol/admission.json) | Sources, slices, masks, gates, query identities and all 1,281 case identities. |
| N/C input identities | [pins.json](../additional/reference/inputs/pins.json) | Exact source commits, URLs, byte lengths and SHA256 values. Raw graphs are separate. |
| Historical N/C comparison records | [reference/results/](../additional/reference/results/) | N numerical records and C status/classification/increment records; their comparison scopes differ. |
| Complete supplied N/C replay | [replay/cases/](../additional/replay/cases/) | One `case.json` and `result.json` per case, with method outputs, assignments and certificates. |
| Final N/C answers | [final_classifications.csv](../additional/results/final_classifications.csv) | 3,843 rows. Use `merged_final_classification`, not a component-bound label. |
| Comparison and certificate summaries | [comparison.json](../additional/results/comparison.json), [certificate_summary.json](../additional/results/certificate_summary.json), [VERIFICATION.json](../additional/results/VERIFICATION.json) | Retained aggregate receipts and their stated execution/verification scope. |
| N/C scientific implementation | [reference/](../additional/reference/), [frozen_code.json](../additional/reference/provenance/frozen_code.json) | Frozen implementation and its source identity. Do not add files inside this manifest-protected directory. |
| Optional N/C replay and independent checks | [tools/README.md](../additional/tools/README.md) | Portable queue wrapper, comparison, summary and raw-input certificate audit. |

## Reading order and limits

Use the [RQ evidence map](rq-evidence-map.md) to locate a manuscript claim and the [results catalog](results-catalog.md) to inspect its complete data. Use the [input contract](input-contract.md) and [masking protocol](masking-protocol.md) to establish the domain in which the evidence applies. Then choose the relevant level in the [verification guide](verification.md) and follow [reproduction.md](reproduction.md).

The mathematical conditions and proofs retained in the manuscript are not replaced by this navigation. An assignment establishes attainment; a universal statement additionally needs a valid bound or complete enumeration over the declared domain. A final variable classification requires accepted evidence for both truth values. Neither a successful file hash nor a zero process exit code establishes those facts by itself.

See [execution-scope.md](execution-scope.md) before interpreting historical timings, the complete supplied replay, or the two-case portable-wrapper validation as a new execution.

# Portable schema v1

`CERTIFICATE.json` has exactly these top-level keys:

- `schema_version`: 1.
- `analysis_id`: `tp_remaining_order_5_63_six_resource_v1`.
- `target`: `{A:5, B:63, objective:"H_all6-H_DEV_MER"}`. Bits are DEV=1,
  REP=2, MER=4, REV=8, COM=16, CHE=32.
- `input_manifest_sha256`: the fixed original 103-input manifest identity.
- `input_count`: 103; `model_graph_rows`: 200; `subset_bound_count`: 12600.
- `resource_classes`: DEV, REP, MER, REVIEW, ISSUE_COMMENT, PULL_COMMENT.
- `models`: independently checkable pooled counts for both T and P.
- `rows`: exactly one T and one P row for every original pinned graph.

`SUMMARY.json` equals the complete certificate header without `rows`, plus
`certificate_sha256`. These scientific outputs contain no absolute root paths,
working-directory references, program hashes, or dependencies on old reports.
Code identity and proof provenance belong in the separate delivery manifest.

Each row includes the graph's pinned relative path/hash/size, all counted USER and
excluded BOT indices, all missing object indices and full denominator, all anchor
profiles and histogram, and both anchor target counts. `resource_classes` holds
six disjoint actual object lists; `missing_objects_outside_six_classes` explicitly
retains the rest of the completion domain.

`departures` contains every anchor DEV–MER account, including accounts with an
empty `positive_singleton_objects` list. Only nonempty alternatives are positive
departure candidates. An entrant record includes account, anchor mask, and a
role-to-pool-ID map. `necessary_or_pool_catalog` is lossless de-duplication of the
actual necessary object lists, not an inference of independence or reachability.
For P REV each pool includes **all** eligible Review-or-Pull-Comment alternatives.

`all_63_bounds` contains every nonempty subset of the six class labels exactly
once. Class labels are serialized lexicographically within each subset. Each
bound stores actual union `supply`, candidate `charged`, candidate `free`, and
`positive_gain_upper = free + min(charged,supply)`. `selected_bound_index` selects a
minimum. `selected_certificate` explicitly lists its actual resource objects,
charged accounts, and free accounts. `full_domain_F_upper` is that graph's anchor
F plus its selected gain allowance. A nonnegative per-graph bound does not prevent
a negative pooled bound, and a nonnegative pooled bound proves no reversal.

Model summaries preserve every count and both outcomes. `sharpness_claimed`,
`minimum_budget_claimed`, and `family_expansion_permitted` must all be false.
Producer status is `STRICT_ORDER_BOUND_PENDING_AUDIT` iff its bound is negative,
otherwise `UNKNOWN`. Only a successful independent verifier emits the audited
strict/non-strict-family classification. All outputs preserve P's negative result.

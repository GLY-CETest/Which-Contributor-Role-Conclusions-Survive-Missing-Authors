# Certificate and output schema

The schema identifier is `bundle-endpoints-v1`. All files are UTF-8 JSON. Scientific row identities use **package-relative** graph paths, source SHA-256, source byte length and original graph node indices; no development-directory paths are required.

## Common identity and conventions

- `RUN_IDENTITY.json`: schema, program basename and SHA-256, input-manifest SHA-256, graph count, Python version and dependency declaration. This is provenance, not a verification-success marker.
- Each graph row contains `file`, `input_path`, `input_sha256`, `input_bytes`; model-dependent rows also contain `model` (`T` or `P`). Verifiers check these against pinned raw inputs.
- `object_index` and `account_index` are indices into the source graph's `sortedNodeAddresses`. Addresses are included in assignments/profiles as readable redundant identities.
- Every missing object appears exactly once in each complete assignment. `author_index: null`, `author_address: "EXTERNAL"` denotes an external author, not an empty author set. Known authors are not assignment variables and remain unchanged.
- R permits present USER and BOT recipients; T/P permit present USER recipients only. Known BOT authors remain fixed other-author witnesses in T/P.
- Edges are canonically hashed as UTF-8 lines `object_index,account_index\n`, sorted by object then account. The verifier independently regenerates all positive singleton edges before comparing this digest.
- Matching/branch ordering is deterministic. When branches tie, the first maximum-gain branch is selected. Individual role-bit encodings are implementation-local; cross-implementation profile comparisons use named roles.

## R constructor output

| File | Content |
|---|---|
| `matching_vertex_cover_certificates.json` | 100 rows: complete candidate-edge count/hash, matching pairs, left/right vertex-cover indices and equal cardinalities |
| `complete_author_assignments.json` | 100 complete assignments, including external leftovers |
| `per_graph_comparison.json` | Anchor, role/event capacities, three upper-bound stages, matching gain, exact endpoint and typed slack |
| `builder_summary.json` | Pooled capacities, endpoint, roles and slack summary |
| `matching_implementation_identity.json` | Constructor source identity |

The independent verifier checks valid disjoint matching endpoints, regenerates all edges, checks each edge is covered, and requires cover cardinality = matching cardinality. It replays all six roles under the complete assignment, checks nonrecipients remain at their anchor, and checks the attained objective equals anchor plus matching size. The singleton-family condition is checked from raw reaction witnesses, not assumed from the expected endpoint.

## T/P constructor output

| File | Content |
|---|---|
| `all_matching_cover_certificates.json` | 200 graph/model rows; singleton edge identity, multi-object family, selected branch and all branch certificates |
| `all_branch_author_assignments.json` | Complete legal author assignments for all 237 branches |
| `selected_complete_author_assignments.json` | Convenience view of the selected assignment for each of 200 rows; not a replacement for all branches |
| `per_graph_comparison.json` | All 200 capacity/endpoint/slack rows, branch gains and selection |
| `builder_summary.json`, `builder_identity.json` | Pooled results and constructor provenance |

All P families are singleton. One T account has 37 alternative two-object bundles. Its graph has 38 branches: no bundle, or exactly one of these bundles. A selected bundle contributes fixed gain one; its account and both objects are removed before the residual matching. Every branch stores the fixed account/object indices, residual matching, vertex cover, residual edge identity and gain. All other graph/model rows have one branch.

The T/P verifier derives the full minimal-bundle family independently; it rejects missing/extra expected branches, reuse of fixed resources, malformed assignments, nonedges, uncovered edges and inconsistent gains. It replays every branch and verifies the selected branch attains the maximum over this exhaustive partition. It does not treat matching as exact for unrestricted multi-object families.

## Independent verification output

R writes `independent_per_graph_verification.json`, `independently_replayed_account_profiles.json` and `independent_verification_summary.json`.

T/P additionally writes `independent_all_branch_verification.json` (237 rows), `independently_replayed_selected_profiles.json` (200 rows) and `parent_type_capacity_explanation.json` (200 independently qualified rows). The branch file records matching/fixed gains, internal/external assignment counts, full-profile hash and replay count. Complete selected profile tables give anchor and attained named roles for each counted account.

The parent-type output is explicitly **post-hoc and conditional**. It independently checks its premise before reporting a finite refined bound; an unqualified row has a null bound, not an invented finite certificate. The acceptance regression confirms all 200 fixed-input rows qualify and their refined bounds equal the independently attained endpoints.

All verifiers exit nonzero on failed checks and write the final success summary only after all graphs pass. Optimized Python modes are explicitly unsupported because they disable assertions. Neither an expected numeric endpoint nor a matching without a checked cover and legal role replay is sufficient verification.

# Fixed controlled-masking protocol

The controlled study uses the same two pinned source snapshots and all 61 repository slices as N. Both schemes use three fixed seeds and all R/T/P models. The authoritative constants and case identities are [parameters.json](../additional/reference/protocol/parameters.json) and [cases.json](../additional/reference/protocol/cases.json); the fixed mask manifests are under [reference/inputs/masks/](../additional/reference/inputs/masks/).

## Eligible units and selection counts

The seeds are exactly `EBCE-expansion-v1-1`, `EBCE-expansion-v1-2` and `EBCE-expansion-v1-3`.

- **C-object:** within each repository and each object type Commit, Comment, Issue, Pull and Review, rank originally known-single-author objects and select `floor(n_type / 20)`.
- **C-pair:** form distinct directed Comment-to-Issue/Pull/Review parent pairs with both endpoints originally known-single-author. Rank all such pairs within the repository and select `floor(n_pairs / 20)`. Mask the union of their native endpoint identities, so a parent shared by several selected pairs is hidden once.

These are distinct 5% unit rules; pair selection is not 5% of objects. Zero selections remain in the fixed registry without replacement: C-object has 11 zero-new-mask repositories per seed and C-pair has 30. The resulting 366 masks generate 1,098 model cases. Their 3,294 query slots include all original applicability gates.

## Byte-exact ranking and tie breaking

Compute SHA256 over the following UTF-8 JSON payloads:

```text
object: [seed, source_commit, repo_native_address, object_native_address]
pair:   [seed, source_commit, repo_native_address, [comment_address, parent_address]]
```

Serialize with `json.dumps(value, ensure_ascii=False, separators=(",", ":"), allow_nan=False)`, then UTF-8 encode, with no byte-order mark and no trailing newline. Native addresses remain the original string-token arrays: do not normalize Unicode, substitute aliases or serialize display strings. Sort the SHA256 digest bytes in ascending order; break a digest tie by the canonical native-identity JSON bytes. The same exact mask is reused across R/T/P.

## Overlay and completion domain

Hide the whole valid AUTHORS slot of each selected object, including repeated edge representations. Apply an overlay; do not edit the source snapshot. Preserve known multi-author slots, parent, merge, reaction and all other non-author topology. Fix the counted population from the original unmasked graph, without recomputing it after author removal.

Let the natural-missing set be `M_N` and the newly hidden known-single-author objects be `M_mask`; every controlled completion covers `M_C = M_N union M_mask`. Natural missingness is not imputed away. Held-out authors validate mask construction and author-domain membership only, not case selection or candidate filtering. A held-out BOT author maps to the external representative for T/P. Restoring the newly hidden authors alone is not a complete assignment when natural unknowns remain.

C certificates are generated for C; they are not imported from N. Shared topology, repeated masks and repeated models do not create independent natural samples. Original multi-author applicability gates remain in place.

## Oracle, resource limits and independent checks

The oracle enumerates the full combined domain only when `(|U| + 1) ** |M_C| <= 200000`; vertical bars denote set cardinality. It does not crop the domain or condition on held-out authors. In the fixed registry, 396 cases complete enumeration and 702 exceed this domain cap. The latter are size-inapplicable, not timeouts.

The historical protocol uses one worker, 4 GiB RSS, 60 seconds for enumeration and a shared 60 seconds for all structural stages, with a 50,000-node packing cap. Its two-pass scheduling and recorded timing are detailed in [execution-scope.md](execution-scope.md); portable reference execution has a different one-pass schedule and cannot be presented as a replay of those timing conditions.

The independent checks reconstruct all 366 masks, fixed populations, overlays and 1,098 case identities; regenerate the 990 applicable bundle families and verify optimality/attaining assignments; replay enumeration endpoint assignments; and audit all 3,294 query rows and increment strata. Enumeration completeness is checked through implementation/domain/assignment-count evidence, not an unrecorded second exhaustive run. The retained checks also compare the embedding of N into C. [Results-catalog.md](results-catalog.md) distinguishes classification additions, endpoint additions and bound tightenings.

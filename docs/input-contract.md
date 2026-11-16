# Input acquisition and additional-study contract

This document provides input acquisition for both studies and the operational contract for the fixed natural-missingness (N) and controlled-masking (C) evaluation. It supplements the manuscript's mathematical definitions and applicability conditions.

## Published-npm inputs

The original audit uses `SOM-Research/NonCodingRoleAnalysis-NPMPackages` at fixed commit `987c7e9bc19b46144c4e31ee3c1070b39ce7e454`. [INPUT_DOWNLOADS.json](../INPUT_DOWNLOADS.json) lists the exact public URLs, byte lengths, SHA256 values and local destinations. The 100 graph snapshots plus `analysis/repo_information.csv` and `analysis/groups_information.csv` are 102 distinct input files occupying 103 required paths, because the groups table is required at two locations. [EXPECTED_SCIENTIFIC_INPUTS.json](../EXPECTED_SCIENTIFIC_INPUTS.json) records the required scientific input identities.

From the repository root, run `python -B download_inputs.py` to explicitly acquire the pinned inputs, followed by `python -B download_inputs.py --check-only`. Existing differing files are not silently overwritten; missing inputs are an incomplete-input status, not a scientific negative. Raw graph and source-table bytes are not redistributed in this package. See [reproduction.md](reproduction.md) for obtaining inputs from an existing complete package, and [DATA_RIGHTS.md](../DATA_RIGHTS.md) for attribution and rights boundaries.

## Additional-study entry points

The authoritative machine-readable entries are [pins.json](../additional/reference/inputs/pins.json), [admission.json](../additional/reference/protocol/admission.json), [cases.json](../additional/reference/protocol/cases.json) and [parameters.json](../additional/reference/protocol/parameters.json). The following contract concerns these additional N/C inputs.

## Sources and repository slices

| Source | Fixed commit | Repository slices |
|---|---|---:|
| `1Hive/pollen` | `32b9e66d6b8207e2b700d275b86ca029fe33c628` | 53 |
| `sourcecred/cred` | `b24916191925bf4014d5f4748ff08424d80f26c6` | 8 |

All 61 present native REPO slices are retained; no slice is selected for a favorable method gain. No candidate slice is empty or lacks eligible objects. The records identify these two fixed snapshots, but do not establish the original collector's selection rationale or comparable observation periods. Non-overlapping addresses do not resolve repository renames or shared people across sources.

Raw graph files are not bundled. The two pinned URLs, byte lengths and SHA256 digests identify the exact byte streams; put them under the separate input root paths `inputs/1Hive__pollen.graph` and `inputs/sourcecred__cred.graph`. Source names, current default branches or later snapshots are not substitutes.

## Objects, valid edges and repository closure

Principal objects are present Commit, Comment, Issue, Pull and Review nodes, together with the repository anchor. Repository attribution and parent/merge closure are checked. A valid edge has both endpoints present. Known author slots, qualifying parents, reactions and merges are retained; reference and mention edges may establish account incidence even when they are not role-generating evidence.

For R, the counted population consists of present USER or BOT accounts incident to the repository through any original valid edge, including initially empty profiles. T/P count only USER accounts. Known BOT authors remain evidence even when not counted in T/P. Globally isolated accounts are excluded. This is an explicit incident-account population; it is not asserted to recover an undocumented historical collector population.

## Author-completion domain

An eligible natural-missing object has no valid AUTHORS edge. The checked snapshots have no separate dangling-author-edge variation. Each unknown object receives one shared author choice from the fixed counted population plus one external representative. Its choice is used consistently across every consequence of that object. The all-external assignment supplies the common anchor; it does not estimate the most likely historical authors.

For C, author populations are fixed from the original unmasked graph. Natural unknowns remain unknown, newly masked slots join them, and the completion domain covers their union. Known multi-author slots and all non-author topology remain unchanged. Held-out authors are used to validate masking and domain membership, never to restrict candidates or select cases. A held-out BOT author maps to the external representative for T/P. With natural unknowns still present, restored held-out slots alone do not define a complete historical assignment.

## Applicability gates

The original single-author gate holds for 55 repositories: 51 pollen and four cred. Six repositories remain `pending_review` for the exact bundle result because of original multi-author evidence. Typed/bundle bounds must retain their explicitly stated soundness conditions; a successful file or process check must not promote pending exactness to verified exactness.

For N, the 61 repositories across R/T/P yield 183 cases and 549 query slots. REP/COM has 165 applicable exact-endpoint slots and 18 pending slots; the other 366 slots are outside this bundle query's scope. Of 26 zero-natural-missingness repositories, 23 are applicable and three pending; among 35 positive-natural-missingness repositories, 32 are applicable and three pending. Source-pooled exact bundle claims remain pending because each source includes pending repositories. C preserves the original gates across all masks and models.

L0/L1 arguments retained in the manuscript specify how bounds are interpreted in the presence of fixed multi-author evidence. This document does not broaden those guarantees or replace their proofs.

## Independent evidence checks

Raw-input checking regenerates object families, roles and relevant matching/cover structures and replays complete assignments against the pinned graph. Enumeration endpoint assignments are independently replayed; enumeration completeness relies on the frozen implementation, declared domain size and checked assignment count rather than a claimed second full exhaustive enumeration. Evidence identity is bound to the pinned source, slice/mask identity and distributed code.

The 1,281 complete replay case outputs and their merged classification index are the current reproduction entry. Historical light-weight N/C records supply comparisons within their documented field scope, not substitute endpoint certificates. See [verification.md](verification.md) and [execution-scope.md](execution-scope.md).

# Provenance and transformations

## Research source

The analytical authority is the author-controlled complete research archive
dated 30 July 2026. Later reproduction bundles are not primary data sources.
The initial parameter specification dates to 21 June 2026; the revised construct
and holdout protocol were frozen on 28 July 2026. The September selection,
uncertainty, and matched-gate analyses are post-hoc additions, not a backdated
part of the freeze.

The private build checked the designated archive's container/file manifest,
the original substrate hash in the construct specification, and the original
specification hash in the freeze record. Both retained valid Phase 1 workbooks
matched the original lock hashes. All 72 Supported-only function sets, primary
judgments, sufficiency categories, and persistence ratings per reviewer matched
the retained case vectors. The original workbooks and private extraction audit
are not distributed here; this build-time check cannot be independently repeated
using only the public candidate.

## Transformation register

1. Remove `canonical_username` and `organizations` from the 65-field developer
   substrate and 88-field official output. The resulting tables have 63 and 86
   fields. No numerical field, stored gate, or functional label is changed.
2. Replace developer identifiers with unrelated random tokens consistently in
   every join. Keep the original-to-token map only in the private author audit.
3. Replace case identifiers with C001–C072, preserving their former sorted case
   sequence. Preserve source table order and fixed proxy-fold assignments. This
   maintains tie ordering, paired bootstrap draws, and fixed-fold comparability.
4. Reduce the holdout linkage to case token, developer token, and stratum.
   Exclude free-text summaries, usernames, original selection hashes, and notes.
5. Retain valid Phase 1 coded judgments, including a separate long-form table of
   720 individual function judgments. `Supported` alone enters reference sets;
   `Unclear`, `Not supported`, and `Unable to judge` remain distinct in that table.
6. For Phase 2, remove free-text notes and duplicated Phase 1 fields. Its coding
   is extracted from the retained July submission table; it remains explicitly
   secondary and revealed-output data.
7. Retain only seven proxy count fields needed by the diagnostic models and the
   original M2 fold/outcome rows. Stored probabilities and unused identity,
   organization, and raw milestone fields are excluded. Three endpoints × 4,345
   developers produce 13,035 retained fold rows.
8. Preserve historical specifications byte-for-byte. Their original input
   hashes remain historical references. Use the new `data/INPUT_MANIFEST.json`
   for candidate-file integrity; do not overwrite a frozen hash with a derived
   input hash while pretending the original file is unchanged.

The private build verified identical ASTs for ten retained frozen-core functions.
Portable analysis versions preserve the existing computational functions, seeds,
thresholds, and resampling order. Only input transport, output paths, integrity
checks, and package-facing explanations are adapted. Original source scripts and
manuscripts were not edited by this packaging task.

## Repeatability and numerical precision

`CompleteArchive` is a historical compatibility class name. Here it reads only
manifest-listed local files; it cannot access the author archive. The public
loader independently evaluates the frozen decision functions for all 13,501
rows and compares all 23 added outputs. Categorical decisions must match;
numerical fields use absolute tolerance 1e-15. On the tested Windows runtime,
three geometric means and six dependent adjusted values differ from archived
serialization by approximately one binary64 ULP. Stored reference strings are
retained for exact downstream regression after this check. This is a floating-
point portability allowance, not threshold adjustment or replacement of data.

Expected tables are regression targets, not independent observations. Some
historical descriptive tables and intervals are supplied for inspection only;
the run report and result map identify the computations actually rerun. Original
upstream source assembly and semantic gates are accepted as retained inputs.

## Protocol deviation retained in the record

An earlier AI-assisted Reviewer A Phase 1 return was invalidated and excluded.
The retained A input is the valid no-AI re-evaluation checked against its lock.
No invalid return, sealed return, password file, or identifying expert note is
included in this candidate. Excluding invalid inputs does not erase the protocol
deviation; its consequence should remain accurately described in the manuscript.

File locks establish integrity of retained returns, not independence of reviewer
roles, ethical permission, or absence of prior exposure. The 26 early-pilot case
identifiers and reviewers' development roles remain separate author facts.

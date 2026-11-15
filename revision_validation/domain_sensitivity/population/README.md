# Finite new-account sensitivity

Run `audit_open_population.py` as described in the parent README. Inputs are the
100 graphs pinned by `EXPECTED_SCIENTIFIC_INPUTS.json`; each byte length and
SHA256 is checked. The unchanged `science/code/object_evaluator.py` supplies the
R/T/P interpretation, with explicit UTF-8 input for platform portability.

## Domain and proof

For a graph with `m` missing-author objects, augment its original counted account
population with `m` fresh USER slots. Fresh accounts have no additional observed
edges or actions. Each missing object goes to exactly one original account,
one fresh slot, or external. Different objects may share a fresh author. At
most `m` fresh slots suffice for any partition of the missing objects among new
authors; unused slots have no roles. All original graph relations remain fixed.

Extend the all-external anchor with these roleless slots. Only recipients can
change role profiles. Each account contributes `q = 1` for a singleton, `-1` for
a multirole profile, and `0` for a roleless profile to the majority margin `D`.
There are at most `m` recipients, and each contribution changes by at most two,
so `|D - D0| <= 2m`. This certifies 69 always-positive and 13 always-nonpositive
projects in each model.

Airtap is a further always-positive project. Its 111 missing objects are all
unmerged Commits supplying DEV only. Its 33 DEV-only original accounts stay
singletons; only nine other original singletons can become multirole. Each
active fresh account is DEV-only and cannot reduce `D`. Thus `D >= 26 - 2*9 = 8`
in R and `D >= 27 - 2*9 = 9` in T/P. The T/P counted population excludes one BOT.

The 14 previously variable R projects and 15 previously variable T/P projects
remain variable because their fixed-domain assignments are still permitted.
Their status is read from the retained
`observed_run/majority/current/CURRENT_MAJORITY_300.json`; this checker does not
replay those historical witnesses. It constructs and fully replays positive
completions for the remaining formerly nonpositive projects, as described below.
Together these certificates give exactly **70 always-positive, 17 variable,
and 13 always-nonpositive projects** in each model for the stated enlarged
domain. This is a domain-specific classification, not an author recovery claim.

## Complete construction

Give each missing unmerged Commit its own distinct fresh USER; leave every other
missing object external. All old accounts retain their exact anchor role sets,
and every new account has exactly DEV. There are 2,493 fresh accounts: 2,668
missing Commits minus 175 merged Commits. Each project's `D` increases by the
number of these new accounts.

| Project | Fresh accounts | R margin | T margin | P margin |
|---|---:|---:|---:|---:|
| IgniteUI | 505 | -21 to 484 | -23 to 482 | -22 to 483 |
| vanilla | 350 | -9 to 341 | -11 to 339 | -16 to 334 |
| A-to-Z | 2 | 0 to 2 | Already variable in the fixed domain | Already variable in the fixed domain |

The construction has 87 strict-majority projects in each model, compared with
anchor counts R=84, T=85, P=85. Its pooled DEV-only counts are R=3293, T=3287,
P=3269, each ranked fourth. In R its first six configurations are CHE 11759,
REP 4988, COM 3565, DEV 3293, COM-CHE 1900, REP-CHE 1093.

These are attainable constructed counts, not probabilities or universal ranking
guarantees in the enlarged domain. Merged Commits supply MER and cannot be
counted as DEV in this construction. Adding new observed behavior or graph
edges would define a different sensitivity analysis.

## Outputs and provenance limits

- `results/SUMMARY.json`: field inventory, pooled rankings, classifications,
  dependency hashes, and the exact domain.
- `results/PROJECTS.json`: all 100 R graph statistics.
- `results/ALL_MODEL_PROJECTS.json`: all 300 model/graph statistics and bounds.
- `results/ASSIGNMENTS.json`: graph hashes, native object addresses, and synthetic
  fresh account indices. Every other missing object defaults to external.

All 198274 raw nodes have description/index/timestampMs fields; all 440641 edges
have address/dstIndex/srcIndex/timestampMs fields. There is no dedicated raw
commit-header, author/committer email, missingness-mechanism label, deleted-account
flag, or historical identity-mapping field. Addresses and free-text descriptions
are not mechanism annotations. The 2668/3037=87.85% missing-Commit proportion is
an object-type proportion and cannot distinguish historical causes.

Same-author, same-email, or forced-external restrictions require additional
provenance evidence. Native source addresses are public corpus evidence, while
fresh indices are hypothetical labels; neither is release-author metadata.

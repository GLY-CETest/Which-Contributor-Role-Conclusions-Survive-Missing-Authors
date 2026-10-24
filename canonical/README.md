# Deterministic rank-reversal certificate

From any working directory, run:

```sh
python /path/to/role-reproduction/canonical/run.py --out /new/output
```

Python 3.10+ and the standard library suffice. The default graph package is
`../science`; override it with `--graphs-package` if needed. All 100 graph
byte counts and SHA-256 hashes are checked before computation. The output
directory must be new. Assertions must be enabled.

The entry copies code into `OUTPUT/runtime/` and genuinely executes:
1. The deterministic global-cap construction.
2. The explicit-project-quota construction.
3. Recalculation of all seven degree-certificate rows.
4. Independent object/edge-based role evaluation and reconstruction.
5. Independent quota/degree verification and equality of both constructions.

No optimization solver, old assignment file, precomputed account masks, or
manuscript PDF is used as computational input. The seven expected degree rows
are a reference against which freshly recomputed rows are compared. All full
assignments and account masks are generated anew.

Expected: 100 graphs; 3,037 missing objects; base allocations 632 DEV, 90 MER,
14 REV and 18 Issues; 54 additional Issues; total 808 internally allocated
objects and 2,229 external assignments. The final pooled counts are
COM–CHE = 1,164 and REP–CHE = 1,165. The independent evaluator generates 85,104
account-stage masks (28,368 fixed accounts at three stages); its stage
histograms and independently reconstructed complete assignments match the
constructor, with zero errors.
The 808 budget is sufficient, not a claim of global minimality.

`REPORT.json` records actual exit statuses and timings; individual logs are
beside it. `runtime/RESULT.json`, `QUOTA_RESULT.json`,
`CANONICAL_QUOTA_CONSTRUCTION.json`, `EXTENSION_DEGREE_CERTIFICATE.json`,
and `ACCOUNT_ROLES.json` are freshly generated numerical evidence.
A failed command stops the entry and records failure, not success.
Portable-path adaptations and original/packaged code hashes are listed in
`SOURCE_ADAPTATIONS.json`. Scientific predicates and selection logic are unchanged.

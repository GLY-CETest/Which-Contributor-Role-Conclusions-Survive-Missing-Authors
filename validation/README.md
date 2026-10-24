# Independent enumeration and allocation validation

## Run

From the package root, using Python 3.10 or later (standard library only):

```
python validation/run.py --out ../validation-results
```

This reads `science/inputs/graphs` and the frozen endpoint JSON files in
`science/reference/prior_core/coherent_completions/results`. It writes only the
chosen new output directory, which must be outside the package root. Existing
output directories and optimized Python execution (`-O`/`PYTHONOPTIMIZE`) are
rejected to avoid overwriting old receipts or disabling checks. Input SHA-256 values are checked against the frozen
source inventories and recorded in `input_hashes.json`.

## Provenance and scope

This is a **reconstructed implementation**, not recovery of the original checker
bytes. The original full-domain checker and original optimization driver were
not present in the recovered companion. This implementation follows the
submitted R-model definition and independently parses the graph JSON; it does
not import the archived graph evaluator or optimizer. It does not change the
inputs, completion rules, query family, or archived scientific results.

Checks actually executed:

- Reconstruct the distinguished actor set and quotient domain in all 100 graphs;
  compare their sizes and metadata to the frozen outputs. Distinguished actors
  include known commentators/reactors that compare with missing authors, plus
  known eligible parent authors of missing Comments. The remaining accounts are
  grouped by baseline role mask, retaining at most m representatives per group.
- Recount USER, BOT, REPO and the 139 missing Comments with missing-author
  eligible parents.
- Enumerate every original account plus external assignment in the six mixed
  exact-enumeration graphs: 3,629,164 completions. Independently enumerate their
  reconstructed quotient domains: 179,551 completions. Compare all nine metric
  intervals in each graph with the archived endpoints (54 intervals).
- Recompute the 25 direct-only graph optima by an integer resource dynamic
  program, comparing all nine metric intervals (225 intervals). The state tracks
  consumed supply per direct role. Each account can receive each new role at
  most once; redundant actions may go to external. Per-state objective minima
  and maxima are tracked separately, not assumed jointly attainable.

Nine metrics: nonempty, single, multi, coding-and-noncoding, single-minus-multi,
retained/new multi, and retained/new coding-and-noncoding.

The full-domain check is independent of quotient reduction, but both use this
checker’s raw-graph semantics. The frozen outputs provide a separate comparison
oracle; their values are not used to calculate the new endpoints.

## Explicit remaining gap

The exact historical test specification and source for **2,736 generic-account
signatures** were not recovered. This package does not relabel a different count
as that test or claim to have rerun it. All-graph structural domain checks and
six-graph full-domain enumeration provide executable checks of the relevant
quotient construction, but are not byte-identical recovery of that historical
test. Other package entry points handle other claims; this directory alone is
not a whole-paper reproduction and does not establish exact R intervals for T/P.

`summary.json`, detailed intervals, source/input hashes, and the enclosing run
log distinguish fresh computation from frozen reference records. No historical
paths, personal author identifiers, or local account names are required by this
checker. Public graph account names remain source data, not submission-author
metadata.

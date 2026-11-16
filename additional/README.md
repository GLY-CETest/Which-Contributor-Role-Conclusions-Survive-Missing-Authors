# Additional N/C evaluation

The fixed registry contains 183 natural-missingness (N) and 1,098 controlled-masking (C) cases, each with three queries. Raw graphs are acquired separately from `reference/inputs/pins.json`. All source/mask identities, scientific kernels and complete new replay outputs are retained.

## Read final classifications

Use `results/final_classifications.csv`, column `merged_final_classification`, rather than a component's `classification` field. A component bound can remain `unresolved` even when two complete assignments establish a variable answer. For example, N-0031's REP/COM query has anchor F = -1 and an attained F = 0: its bundle bound label is unresolved, but the merged final result is **variable**. This index is derived without modifying scientific outputs.

Merge rule: start with L1's bound classification; if unresolved, add the oracle's accepted query evidence. For REP/COM, a verified bundle bound may certify a universal answer; otherwise its accepted opposite-answer witnesses (including saved oracle evidence in C) establish variable. No evidence sufficient for either leaves unresolved. See `tools/check_final_classifications.py` for a complete machine-readable check.

Expected N totals are 477 universal, 30 variable and 42 unresolved; positive-natural-missingness totals are 243/30/42. C totals are 2,356/239/699. C's 111 endpoint additions without a new classification include three simultaneous bound tightenings: tightening is a separate dimension.

## Commands

From this directory, on Linux with Python 3.10+ and `/proc`:

First obtain the two pinned source files in a separate input directory using the [explicit download instructions](../docs/reproduction.md#5-check-supplied-nc-certificates-against-pinned-raw-inputs). The first three commands below need no raw inputs; the last two require that prepared input directory.

```sh
python -B reference/reproduce.py verify-package
python -B reference/reproduce.py selftest
python -B tools/check_final_classifications.py --root .
python -B reference/reproduce.py verify-inputs --input-root /path/to/inputs
python -B tools/audit_certificates.py --package reference --input-root /path/to/inputs --results replay --out /path/to/new-audit --budget-seconds 600
```

To rerun methods, use the following sequence with verified inputs and a new output directory outside the reference and input directories:

```sh
python -B tools/replay_registry.py --package reference --input-root /path/to/inputs --out /path/to/new-run --pilot
python -B tools/replay_registry.py --package reference --input-root /path/to/inputs --out /path/to/new-run --resume
python -B tools/compare_records.py --package reference --out /path/to/new-run
python -B tools/summarize_certificates.py --out /path/to/new-run
python -B tools/audit_certificates.py --package reference --input-root /path/to/inputs --results /path/to/new-run --out /path/to/new-audit --budget-seconds 600
```

See [the wrapper instructions](tools/README.md) and [whole-queue acceptance checks](../docs/reproduction.md#7-check-whole-queue-completion). Success requires the new `comparison.json` to cover 1,281 cases and 3,843 queries without mismatches or failed cases, with N/183 and C/1,098 stages complete; the new audit's `state.json` must report 1,281 audited, 1,281 passed and zero failed. These tools can finish normally on incomplete or failed records, so exit code zero alone is insufficient. Missing/pending stages retain their stated meaning.

The retained [verification summary](results/VERIFICATION.json) reports separate raw-input assignment/family/certificate checks for all 1,281 supplied cases. The fixed single-case CLI ran the complete queue; the hardened portable queue wrapper additionally passed two clean-output cases, not a second full queue. All case outputs, the [comparison summary](results/comparison.json) and [certificate summary](results/certificate_summary.json) are supplied. The original full-queue driver/admission log, complete per-case independent-audit log and full portable-pilot logs are not included; see [execution scope](../docs/execution-scope.md). This is a new same-input replay, not reconstruction of the historical schedule or byte-identical historical witnesses. N prior records support numeric comparison; C prior CSV supports classifications and increments, while new C endpoints are verified from included raw-checkable certificates.

The public wrapper's offline check is limited to file integrity and fixed registry; All scientific functions and results are unchanged. An unused local preflight command-line entry is omitted; non-functional module labels are omitted, while all scientific functions and the eight original tests are unchanged.

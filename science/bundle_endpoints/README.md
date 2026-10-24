# Exact REP/COM endpoints from pinned inputs

This module reconstructs and independently verifies the maximum of **COM-only minus REP-only** under the R, T and P role rules. It uses the package's fixed 100 graphs, not additional data. The optimization is standard matching, with an explicitly enumerated exceptional bundle under T; it is not a new matching algorithm.

## Requirements and boundaries

- Python standard library only. Tested with **Python 3.12.14**; no other interpreter version is claimed tested.
- Runtime inputs: `EXPECTED_SCIENTIFIC_INPUTS.json` at the package root and its 100 `science/inputs/graphs/*.json` entries. The three pinned reference CSVs are not endpoint-runtime dependencies.
- Each program independently verifies graph byte lengths and SHA-256 hashes. No downloads, precomputed census, original development directory or third-party solver are needed.
- The four programs are standalone. Constructors and verifiers retain separate raw parsers and role evaluators, with no cross-imports. The verifiers regenerate candidate edges from the raw graphs rather than trusting constructor output.
- Specify fresh output directories **outside the input package**. Existing nonempty directories and overlap between verification output and certificates are rejected. Never modify the pinned input files.
- Use `-B`; the programs reject `-O` and `-OO`, because required checks use assertions.

## Reproduce and verify

Set `PACKAGE_ROOT` to the directory containing `EXPECTED_SCIENTIFIC_INPUTS.json`, and `OUT_ROOT` to a fresh location outside it. These commands work from any current directory, including when paths contain spaces:

```sh
MODULE="$PACKAGE_ROOT/science/bundle_endpoints"
python -B "$MODULE/build_r.py" --package-root "$PACKAGE_ROOT" --out "$OUT_ROOT/r_build"
python -B "$MODULE/verify_r.py" --package-root "$PACKAGE_ROOT" --cert-dir "$OUT_ROOT/r_build" --out "$OUT_ROOT/r_verify"
python -B "$MODULE/build_tp.py" --package-root "$PACKAGE_ROOT" --out "$OUT_ROOT/tp_build"
python -B "$MODULE/verify_tp.py" --package-root "$PACKAGE_ROOT" --cert-dir "$OUT_ROOT/tp_build" --out "$OUT_ROOT/tp_verify"
```

A zero exit status plus `independent_verification_summary.json` is the verification result. A `RUN_IDENTITY.json` alone is not a success marker: it records initialization and can exist after a later rejected certificate. Preserve stdout/stderr and do not interpret partial output as acceptance.

| Fixed-input result | R | T | P |
|---|---:|---:|---:|
| Counted accounts | 28,368 | 28,324 | 28,324 |
| Missing-author objects | 3,037 | 3,037 | 3,037 |
| Positive singleton edges | 423,520 | 418,759 | 418,863 |
| Additional two-object columns | 0 | 37 | 0 |
| Verified graph branches | 100 | 137 | 100 |
| Exact positive gain | 1,405 | 1,367 | 1,394 |
| **Exact maximum COM-only − REP-only** | **−18** | **−326** | **−295** |
| Attained REP-only / COM-only | 3,627 / 3,609 | 3,690 / 3,364 | 3,625 / 3,330 |
| Original typed upper bound minus exact | 0 | 40 | 9 |

Every per-graph result, including zero slack and negative endpoints, is retained. Certificates and complete author assignments establish sharpness; the negative endpoints do not create a new ranking classification. See [semantic scope](SEMANTIC_SCOPE.md) and [certificate schema](CERTIFICATE_SCHEMA.md).

## Acceptance and illustrative tests

The optional acceptance harness also requires the three reference CSVs because it checks that **all 103 pinned package inputs** remain unchanged. It makes independent byte copies before any permission or corruption test; it never modifies the input package's hard-linked files.

```sh
python -B "$MODULE/tests/test_portability.py" --package-root "$PACKAGE_ROOT" --out "$OUT_ROOT/acceptance"
```

This runs the four programs, compares 12 normalized scientific payloads against prior results, performs a real read-only minimal-package relocation with spaces and a different hash seed, applies a Python file-access guard, reruns three illustrative exhaustive fixture programs, and checks rejection of malformed certificates, modified/missing inputs, forbidden outputs and optimized Python mode. The access guard is a test instrument, not an operating-system security sandbox. Its read whitelist includes the relocated package, designated certificate/output paths and Python runtime; networking and child processes are denied during guarded execution.

`--baseline-run DIR` optionally reuses an already completed four-stage run after checking its program hashes. The default runs all stages afresh. `tests/GOLDEN_PAYLOAD_HASHES.json` omits only the newly added `input_path`, `input_bytes` and `input_sha256` fields during canonical comparison; raw-input identities are checked separately. Matching, cover, branch, assignment, role-profile and endpoint payloads are not omitted.

The fixture programs are independently runnable with an explicit fresh `--out`:

- `tests/check_r_bundles.py`: 20,480 local fixtures / 124,416 subset evaluations.
- `tests/check_tp_bundles.py`: 32,000 fixtures / 174,848 subset evaluations per model.
- `tests/check_3dm_reduction.py`: 95 illustrative instances / 1,042,321 worlds.

Finite enumeration supplements, rather than replaces, the mathematical assumptions and proofs. It is not new empirical data or a performance benchmark. `qa/ACCEPTANCE.json` records the tested delivery, and `MODULE_MANIFEST.json` binds this module's files. Package-wide integration is separate; these commands do not edit the manuscript or status tables.

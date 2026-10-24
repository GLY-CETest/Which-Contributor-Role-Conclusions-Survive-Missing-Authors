# Portable R remaining-adjacent-order certificate

Standard-library producer and independently implemented checker for the same fixed 100 graphs. Neither program imports legacy scientific code, reads old ranking reports as an oracle, installs a package, or invokes a numerical solver.

## Run

`ROOT` is the **role-reproduction package root**, containing `EXPECTED_SCIENTIFIC_INPUTS.json`. All 103 pinned inputs must already be materialized. `OUT` and `CHECK` must be new directories outside ROOT, and CHECK must not overlap OUT. Working directory is irrelevant.

```bash
python ROOT/science/remaining_rank/produce.py \
  --package-root ROOT --out OUT
python ROOT/science/remaining_rank/verify.py \
  --package-root ROOT --cert-dir OUT --out CHECK
```

Producer: `OUT/CERTIFICATE.json`, `OUT/SUMMARY.json`.
Checker: `CHECK/VERIFICATION.json`, written only after every check succeeds.

The expected freshly computed maximum bracket is **[-54, -45]**, not an exact endpoint. The bound certifies DEV–MER strictly exceeds all6. Python 3 standard library only; tested with Python 3.12. Do not disable producer assertions (`-O`/`PYTHONOPTIMIZE` is rejected); the checker uses explicit checks unaffected by assertion optimization.

## Evidence and differences from the prior frozen witness

| Quantity | Fresh portable result |
|---|---:|
| Counted account–project occurrences / missing objects | 28,368 / 3,037 |
| Anchor DEV–MER / all6 / difference | 464 / 184 / −280 |
| Departure-capable accounts / conservative all6 candidates | 318 / 3,862 |
| Departure singleton edges | 10,705 |
| New-all6 singleton edges | 1,764 |
| Total positive singleton edges | 12,469 |
| Matching / equal-size vertex cover | 226 / 226 |
| Fresh attained DEV–MER / all6 / difference | **301 / 247 / −54** |
| Safe positive-gain upper / F upper | 235 / −45 |

The old frozen matching instead attained **279 / 225 / −54**. Both have gain 226 and the same difference, but they are different complete assignments. The new reporting integration must take 301/247 from the actual fresh SUMMARY, not mix in the old component counts. The old 10,705 number was only departure columns; total singleton edges were already 12,469.

`PROOF.md` gives the 31-subset charging argument. `SCHEMA.md` defines every output field. The independent checker recomputes every candidate/resource/31-bound record, all positive singleton edges, all full-role histograms, the matching/cover certificate, and every summary field. It checks all 103 input hashes both before and after replay.

## Regressions

```bash
python ROOT/science/remaining_rank/test_portability.py \
  --package-root ROOT --out NEW_PORTABILITY_TEST_DIR
python ROOT/science/remaining_rank/test_tampering.py \
  --package-root ROOT --cert-dir OUT --out NEW_TAMPER_TEST_DIR
```

The portability test makes a minimal relocated package containing only the 103 pinned inputs, their manifest, and the producer/checker/schema. It runs both programs from an unrelated directory in isolated Python mode, requires byte-identical outputs, corrupts a separate unlinked input copy to verify failure, tests output-path protections, and rechecks every original input byte. It never modifies a hard-linked input in place. The tampering test changes substantive certificate fields while recomputing their outer hash, so rejection is not merely a stale-hash test.

No root reproduce script, paper, global status, legacy scientific file, or other worker directory is edited by this stage. Integration remains the caller's responsibility; see `INTEGRATION.md`.

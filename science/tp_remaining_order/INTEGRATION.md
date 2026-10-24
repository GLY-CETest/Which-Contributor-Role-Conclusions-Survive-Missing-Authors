# Root integration handoff — no promotion has been performed

## Evidence and suggested status change

Only for pair `(A=5, B=63)` and the same 100 original graphs:

- T: anchor counts 473/177, `F0=-296`; safe gain allowance 203; therefore
  `H_all6-H_DEV–MER <= -93` in every admissible completion. It is justified to
  replace only the T pair's prior UNKNOWN with certified strict nonreversal.
- P: anchor counts 458/202, `F0=-256`; safe gain allowance 266; therefore only
  `H_all6-H_DEV–MER <= 10`. Retain UNKNOWN and the fixed-family stop. No reversal
  witness, sharp endpoint, or minimum budget is claimed.
- Other comparisons and R's existing `-54 <= max F <= -45` non-exact bracket are
  unchanged. The R endpoint component counts are not reused for T/P.

Retain the already-reviewed ecca0 checkpoint intact. Any incorporation is a new
version and requires its own review; it cannot inherit the earlier review score.
This worker has not edited a root runner, paper, scientific bundle, or global
status. The standalone module and all validation files live only in the new
`ebce_tp_remaining_order_20261022/` research directory.

## Commands for a new staged version (root chooses location)

If root elects to integrate, copy `produce.py`, `verify.py`, and the accompanying
proof/schema/docs into a new staged science directory, e.g. `science/tp_remaining_order`.
Use fresh output directories outside the input package:

```sh
python -I "$MODULE/produce.py" --package-root "$PACKAGE_ROOT" --out "$OUT/tp_remaining_order"
python -I "$MODULE/verify.py" --package-root "$PACKAGE_ROOT" \
  --cert-dir "$OUT/tp_remaining_order" --out "$OUT/tp_remaining_order_check"
```

`PACKAGE_ROOT` is the role-reproduction root, not its parent; it contains the
original manifest and 103 pinned inputs. `MODULE` is the directory containing the
two standalone programs. There are no imports from the surrounding package or
research workspace. No original numerical report is required.

Acceptance requires both models, all 200 rows and 12,600 inequalities, verifier
PASS, unchanged 103 pins, T certified, P UNKNOWN stop, and false sharpness/minimum-
budget claims. Keep the P result in the package and any manuscript discussion;
dropping it would change the declared scope of this bounded study.

## Available receipts

The research directory retains the original complete certificate, per-graph
human-readable table, independent derivation and raw/certificate audit, proposed
main-text/appendix language, and audited decision/bridge. This portable directory
ships smaller copied validation receipts plus their hashed manifest. Validation
receipts are provenance only: the runtime producer/checker never read them as
scientific inputs or as an oracle.

The relocation test includes only 103 pinned inputs, one manifest, and standalone
code, renames the package, and runs both programs from an unrelated cwd under
isolated Python. Its scientific files and the full independent verification
report are byte-identical to the direct run. Tamper tests update the outer hash
before testing scientific mutations, including the specifically dangerous loss
of P Pull-Comment alternatives from a REV OR pool.

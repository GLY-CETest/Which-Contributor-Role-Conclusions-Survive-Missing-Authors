# Portable T/P remaining-order resource certificate

**Result:** T has a safe full-domain bound `H_all6 − H_DEV–MER ≤ −93`.
The same fixed family gives P only `≤ +10`, so **P remains UNKNOWN and stops**.
Neither bound is asserted to be a sharp endpoint; +10 is not a reversal witness.
This module does not change the reviewed ecca0 checkpoint, its paper, or its scores.

## Run (Python standard library only)

`--package-root` is a role-reproduction input root containing
`EXPECTED_SCIENTIFIC_INPUTS.json` and all 103 original pinned files. The manifest
identity is fixed in both independent programs. The computation parses all 100
raw graphs; the three CSV files are hash-checked but do not supply role values.
No old report, old scientific implementation, current working directory, external
solver, package installation, or network access is needed.

```sh
python -I /path/to/portable/produce.py \
  --package-root /path/to/role-reproduction \
  --out /path/to/fresh/tp_certificate
python -I /path/to/portable/verify.py \
  --package-root /path/to/role-reproduction \
  --cert-dir /path/to/fresh/tp_certificate \
  --out /path/to/fresh/tp_check
```

Output directories must be new and outside the input package. Verification output
must also be outside the certificate directory. Both programs reject optimized
Python (`-O`) because assertions implement mandatory validation. They check the
original pinned inputs before and after the calculation and refuse overwrites.
The producer installs its output only after successful input revalidation.

- `CERTIFICATE.json`: all 200 graph-model rows and all 12,600 resource inequalities;
  all raw anchor profiles, actual resource objects, candidate accounts, necessary
  OR pools, and selected charged/free account lists are retained.
- `SUMMARY.json`: complete fixed-family totals and the certificate SHA-256.
  T's producer status deliberately remains `STRICT_ORDER_BOUND_PENDING_AUDIT`.
- Independent `VERIFICATION.json`: `decision=PASS`, T
  `CERTIFIED_STRICT_NONREVERSAL`, P `UNKNOWN_FIXED_FAMILY_STOP`.

The verifier is independently authored: it does not import the producer. It
reparses all pinned graphs, rederives every necessary pool and all 63 inequalities
per graph/model, binds the supplied certificate, and literally evaluates all
108,685 DEV–MER-account/missing-object singleton pairs.

## Fixed scientific scope

Six disjoint object classes: DEV, REP, MER, Review, Issue Comment, Pull Comment.
Every nonempty class union is checked (63 per graph). Resource capacity counts
actual objects once, even when an object is an alternative in many role pools.
The 19 missing Review Comments outside this family remain in the full 3,037-object
completion domain. USER accounts are counted; BOT authors are preserved as known
other authors but are not counted as USER recipients.

CHE cannot newly appear, so each account has positive target change at most one.
Every DEV–MER departure receives a positive singleton alternative; all-six
entrants require a resource from each missing-role necessary pool. Missing COM
requires Issue Comment in both models. Missing REV is Review under T, but Review
**OR** eligible Pull Comment under P. A candidate can be charged only if an entire
necessary OR pool is included in the selected resource union. Merely intersecting
that pool is invalid. Possible own/other and COM/CHE conflicts are conservatively
left in the candidate relaxation, not asserted jointly achievable.

See `PROOF.md` and `SCHEMA.md`. P's nonnegative bound triggers the frozen stop;
this module contains no adaptive search, added resource classes, solver, corpus
world enumeration, endpoint claim, or minimum-budget claim.

## Regression and adversarial checks

```sh
python -I /path/to/portable/test_portability.py \
  --package-root /path/to/role-reproduction \
  --baseline-cert-dir /path/to/fresh/tp_certificate \
  --out /path/to/fresh/relocation_test
python -I /path/to/portable/test_tampering.py \
  --package-root /path/to/role-reproduction \
  --cert-dir /path/to/fresh/tp_certificate \
  --out /path/to/fresh/tamper_test
```

The relocation test uses only the 103 inputs, their manifest, and two standalone
programs, renames the input root to a path containing spaces, and runs isolated
Python from an unrelated working directory. It requires byte-identical scientific
outputs and independent full verification. Test input hard links are never
written or chmodded. Corruption tests unlink one private test link before writing
new bytes, so source input bytes cannot be changed through that link.

Tamper tests recompute the outer certificate hash after scientific mutations;
rejection must come from independently rederived scientific fields, not merely a
stale outer hash. Baseline certificates and all 103 source inputs must remain
unchanged. No existing package is promoted by any test.

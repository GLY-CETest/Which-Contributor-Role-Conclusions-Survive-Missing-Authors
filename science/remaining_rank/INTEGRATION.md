# Caller-owned integration contract

This directory is an isolated producer/checker stage. It does **not** update the root reproduce script, paper, nine-status JSON, or old release.

## Suggested stage commands

For a caller-owned run directory `RUN` outside the package:

```bash
python ROOT/science/remaining_rank/produce.py \
  --package-root ROOT --out RUN/remaining_rank
python ROOT/science/remaining_rank/verify.py \
  --package-root ROOT --cert-dir RUN/remaining_rank \
  --out RUN/remaining_rank_verification
```

Do not pre-create either leaf output directory. On any nonzero exit, do not promote a reporting status. Require `VERIFICATION.json.status == "passed"`, and its independently derived `summary` to match `SUMMARY.json` and the certificate SHA256.

## Status bridge suggestion (only pair A=5, B=63)

Use fresh generated fields, not copied historical component counts:

- `current_status` / `status`: SUMMARY.current_status (`strict_order_certified` here).
- `upper_B_minus_A`: SUMMARY.full_domain_F_upper (−45).
- `attained_A`: SUMMARY.attained_DEV_MER (**301**, not old 279).
- `attained_B`: SUMMARY.attained_all6 (**247**, not old 225).
- `budget`: SUMMARY.matching_gain (226), kind `sufficient`; no minimum budget claim.
- Bound method: `per_graph_positive_event_resource_subset_capacity_bound`; `sharpness_claimed=false`.
- Bound source: `RUN/remaining_rank/CERTIFICATE.json` (`graphs[*].subset_bounds` and selected bound); summary field `full_domain_F_upper`.
- Witness source: the same certificate's `graphs[*].complete_assignment`, not a historical sparse matching. It lists all 3,037 missing objects; null means EXTERNAL.
- Verification source: `RUN/remaining_rank_verification/VERIFICATION.json`.
- Maximum bracket: SUMMARY.maximum_bracket; explicitly **not** an exact attainable interval or a sharp endpoint.

Keep the eight other adjacent-pair records untouched by this stage. If their already established states remain unchanged, this new certificate makes the aggregate **4 strict-order certificates / 5 attained reversals / 0 unresolved**. This stage does not independently re-audit those eight records.

Preserve the prior frozen witness as historical provenance if useful: it attains 279/225 with F=−54. Fresh deterministic matching attains 301/247 with the same F. Using old 279/225 next to the fresh complete_assignment is a provenance error.

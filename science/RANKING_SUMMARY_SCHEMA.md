# Intermediate summary schema and subsequent promotion

The 3-certified/5-reversal/1-unresolved state documented below is the intermediate output of ranking_summary.py, before promote_remaining_order.py. The final R summary is 4-certified/5-reversal/0-unresolved. Do not use the intermediate classifications as the current paper outcome. Current root reproduce.py applies both R and T/P resource promotion stages before rendering the figure. The fields described below remain applicable.

# R adjacent-ranking summary schema

Schema version 2 keeps `CURRENT_R_ADJACENT_NINE.json` as an ordered nine-element
list. The relation masks, anchor counts and current 3 certified / 5 reversal /
1 unresolved classifications are unchanged. The summary builder only parses
supplied evidence, counts stored assignments and checks internal consistency.
It does not evaluate raw graphs or establish a new scientific run.

## Fields

- `legacy` is the complete unmodified historical summary row. `legacy_source`
  identifies that row in the pinned historical JSON, including its byte SHA256.
- `current_bound` is the selected upper bound for B minus A. A negative bound
  supplies the strict-order certificate. These bounds are not asserted sharp.
- `current_witness` identifies the selected complete assignment, its attained
  counts, a sufficient internal-assignment budget, and source descriptors.
  It is not a claim that this witness is globally best or newly optimized.
- `decisive_evidence` is `current_bound` for a certified row, `current_witness`
  for a reversal, and null for unresolved. An unresolved row is neither a
  reversal nor a full-domain nonreversal certificate.
- `status` is a compatibility alias of **current_status**, not legacy status.
  `upper_B_minus_A`, `attained_A`, `attained_B` and `budget` are exact aliases of
  the corresponding **current** objects. Historical values occur in `legacy`.
- `evidence_origin` distinguishes current pipeline evidence from a correction
  derived solely from stored evidence. `summary_builder_performs_raw_graph_evaluation`
  is always false. Only a fresh pipeline's own logs/receipt establish raw replay.

A source descriptor has `root`, `path`, `sha256`, and `selector`. `package` means
the top-level role-reproduction directory; `run` means the top-level numerical
output directory, not ranking/ or figures/. This remains valid when the root
entry copies the nine-row JSON into figures/. For the separately derived draft
overlay, the companion derivation record maps `run` to the preserved observed_run.
Paths are portable, relative and never private machine paths. Standalone ranking
replay now explicitly requires --prior-run and --canonical-run beneath the parent
of --out (the run root); it rejects other layouts before creating output or
evaluating graphs. The root entry already uses this supported layout.

## Selected evidence

REP/COM uses the typed upper bound -18, with the independent typed value as a
crosscheck. Its historical +89 is a valid loose upper bound, not false math;
that bound and the historical status remain explicitly available in `legacy`.
Its selected historical witness is not the evidence for certification.

COM-CHE/REP-CHE uses canonical independent counts 1164/1165 and the deterministic
complete assignment with 808 internal recipients. DEV/REP-COM-CHE uses the
complete 282-object extension with counts 622/623. Budgets are counted from the
stored assignments and checked against the associated construction totals.
The other historical witnesses and conservative bounds are retained with their
sources. The full pipeline already replays historical witnesses upstream;
the standalone builder does not perform that replay.

## Consumers and verification boundary

Root reproduce.py copies the list to figures/R_ADJACENT_NINE.json. Root
figures/render_rank_figure.py reads current_status and the status fallback,
and independently reads canonical construction data for its right panel.
The current-status alias preserves its eager fallback lookup. The retained
science/figures/plot_rank_guarantees_current.py is a **historical standalone
renderer** requiring the older FRESH_48_34_COMPLETE.json layout; it is not the
current root entry's Figure 2 generator. Its status fallback remains compatible.

Run `python -I -B tests/test_ranking_summary.py` from the package root for only
the independently authored stored-JSON schema tests. They import only the new
standard-library-only ranking_summary.py, not any graph solver, downloader or
pipeline module. These tests are not numerical reproduction, plot regeneration,
benchmarking, input acquisition, or an anonymous-access test.

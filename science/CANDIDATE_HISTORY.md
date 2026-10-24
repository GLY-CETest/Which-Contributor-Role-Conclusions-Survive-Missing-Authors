# Evidence for the post-hoc candidate sequence

The companion now includes the unmodified historical three-factor and four-factor numerical summaries in `reference/candidate_history/`. These expose every candidate in each recorded comparison, including the unmatched results. The best three-factor result is 1,150 of 1,200 quantities and 88 of 100 histograms; the four-factor family contains the output-compatible 1,200/1,200 and 100/100 member.

`CANDIDATE_HISTORY.json` supplies a clearly labeled excerpt of the historical reconstruction record and hashes for the original generators, outputs, and full record. The record says the released endpoints were known before both probes and that the fourth factor was added after inspecting residual discrepancies. Its timestamps are reported document fields, not independent proof of the development chronology. This is post-hoc reconstruction, not preregistration, holdout confirmation, or original-extractor recovery.

The two original generators are also preserved byte for byte in `reference/candidate_history/`; the numerical inputs needed for this replay are supplied here. The original generators retain their historical path bindings and trace-export statements, so use the explicit portable replay adapters rather than executing these preservation sources directly. This addendum does not insert new content into those originals or represent newly generated summaries as historical output. The graph-only entry continues to execute the same checked four-factor adapter, which disables per-account trace export. No internal review, controlled study records, or per-account trace export is added here.

This documentation-only change does not alter graph inputs, models, algorithms, reference outputs used by replay, manuscript figures, or numerical conclusions.

## Recompute the three-factor comparison

Run `python3 /path/to/package/code/replay_three_factor_history.py --out /new/output`. The output must not exist and must be outside the package. The adapter verifies the original source, historical summary, aggregate inputs, and all 100 graphs; it disables only the trace-export statement and rebinds local paths. The new eight-candidate numerical summaries are compared field by field with the historical summary. Timestamp and adapter source hash are excluded from numerical equality.


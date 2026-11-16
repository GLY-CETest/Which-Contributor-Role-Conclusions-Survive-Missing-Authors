# Fixed N/C reference replay tools

These wrappers orchestrate the frozen reference implementation; they introduce no new scientific method, sample, mask, seed, or gate. Run on **Linux with Python 3.10+ and `/proc`**, using the standard library. No installer is required. The original CLI enforces phase/RSS/process limits and uses multiprocessing; these tools are not claimed to be platform-independent.

## Input and output layout

`PACKAGE` is the `additional/reference` directory, containing `reproduce.py`, `science/`, `protocol/cases.json`, and `MANIFEST.json`. Do not place these wrappers or output files inside `PACKAGE`: its integrity manifest rejects extra files. `INPUTS` is a separate directory containing `inputs/sourcecred__cred.graph` and `inputs/1Hive__pollen.graph`, retrieved from the exact public URLs in `PACKAGE/inputs/pins.json`. Retain and verify byte lengths and SHA256; no implicit download occurs. `RUN` is a new, separate output directory outside both package and inputs.

Use the [explicit pinned-input download instructions](../../docs/reproduction.md#5-check-supplied-nc-certificates-against-pinned-raw-inputs) before empirical execution. The commands below start in `additional/tools/`; replace the three placeholder paths with your prepared input directory and new run/audit destinations.

```sh
PACKAGE="$(cd ../reference && pwd)"
INPUTS="/path/to/separate-input-root"
RUN="/path/to/new-reference-run"
AUDIT="/path/to/new-audit-output"
python -B replay_registry.py --package "$PACKAGE" --input-root "$INPUTS" --out "$RUN" --dry-run
python -B replay_registry.py --package "$PACKAGE" --input-root "$INPUTS" --out "$RUN" --pilot
python -B replay_registry.py --package "$PACKAGE" --input-root "$INPUTS" --out "$RUN" --resume
python -B compare_records.py --package "$PACKAGE" --out "$RUN"
python -B summarize_certificates.py --out "$RUN"
python -B audit_certificates.py --package "$PACKAGE" --input-root "$INPUTS" --results "$RUN" --out "$AUDIT" --budget-seconds 600
```

Pilot is fixed N-0001 and C-0001, not chosen by favorable outcomes. Resume skips every completed case, including failed cases: failures are preserved rather than retried. An untracked partial output is a blocker requiring investigation, never silently overwritten. The outer runner uses a separate `RUNNING.lock` to reject concurrent writers. If a hard system crash leaves this lock, first establish no process is still writing; preserve any partial outputs and records before deciding recovery. A `STOP_AFTER_CURRENT` file in RUN stops admission of the next case without interrupting an active certificate write.

## Limits and claims

- Registry: 183 N cases and 1,098 C cases, on the original 61 slices and 366 masks.
- Each original case keeps its 60+60-second stages, 125-second supervision, 4 GiB RSS, 200,000-assignment oracle cap and 50,000-node packing limit.
- Outer replay budget defaults to 6,600 charged seconds, leaving 600 of the 7,200-second allowance for independent audit. Charge is the maximum of measured wall and child CPU time, not the sum. Waiting for results is not a new scientific run. Results may differ with resource limits; log those differences rather than tuning the run.
- A CLI exit code of zero alone is not successful whole-case verification: inspect `all_applicable_stages_complete`, oracle/bundle status and proof payloads. Original multi-author `pending_review` remains pending.
- This is a **new same-input one-pass reference replay**, not reconstruction of the historical two-pass schedule or its historical time. No claim of byte-identical historical assignments is made.
- N has retained numeric bounds/endpoints for comparison. C's retained CSV supports status/classification/increment comparison, not historical numeric maxF values. New C endpoints must instead be validated from their complete assignments/families/packing certificates against pinned raw inputs.
- `RUN/comparison.json` must report `replayed_cases = planned_cases = 1281`, `query_rows = 3843`, `mismatch_count = 0`, empty `mismatches` and `failed_cases`, and precisely the complete N/183 and C/1,098 `completion_states`. `AUDIT/state.json` must report `full_case_universe = audited = passed = 1281` and `failed = 0`. Partial progress does not establish the whole-queue result. Both tools can finish normally while recording a mismatch, audit failure or incomplete coverage; run the [read-only acceptance check](../../docs/reproduction.md#7-check-whole-queue-completion) after inspecting their output.

The supplied [case outputs](../replay/cases/) and aggregate [verification](../results/VERIFICATION.json), [comparison](../results/comparison.json) and [certificate](../results/certificate_summary.json) summaries document the retained full reference replay. The original full-queue driver/admission log, complete per-case independent-audit log and full portable-wrapper pilot logs are not included. The fixed single-case CLI ran the full queue; the hardened wrapper has only the reported two-case clean-output validation, not a second full run. See [execution scope](../../docs/execution-scope.md), and retain the logs and receipts of any new execution in its own output directories.

# Reproduction instructions

The repository has two components: root-level npm and `additional/` N/C. Python 3.10+ and enabled assertions are required. Do not use `-O`, `-OO`, or `PYTHONOPTIMIZE`. Numerical code uses the standard library; figures have optional dependencies. These instructions describe available operations, not operations performed during the appendix migration.

## 1. Check supplied records without raw graphs

From the repository root:

```sh
python -B verification/verify_ese_release.py
python -B verification/check_results.py --run observed_run
python -B additional/tools/check_final_classifications.py --root additional
```

The release checker verifies the integrated inventory and the frozen additional reference hashes with platform-independent path handling. The second command checks 133 retained result targets (128 numerical and five figure checks) for the stored 20-stage npm run, without an old PDF binding. The third derives all 3,843 final classifications from the unchanged 1,281 replay cases and compares them with the stored index and historical records. None reruns empirical methods or independently audits raw-input certificates.

On Linux/WSL, the original frozen-reference integrity entry is also available:

```sh
python -B additional/reference/reproduce.py verify-package
```

Its native-Windows path comparison uses backslashes against POSIX manifest keys and can fail despite identical file bytes. The implementation remains frozen; use the ESE release checker on native Windows. See [verification levels](verification.md).

## 2. Acquire the original npm inputs

From the repository root, acquisition is explicit:

```sh
python -B download_inputs.py
python -B download_inputs.py --check-only
```

`INPUT_DOWNLOADS.json` supplies fixed public URLs, lengths and SHA256 pins. The set contains 103 required paths and 102 unique files, including 100 graph snapshots. The downloader rejects mismatches and does not overwrite differing files. `--check-only` exits with code 2 when inputs are missing; this is incomplete input availability, not a scientific result. An existing complete package can be used with `python -B download_inputs.py --from-package /path/to/complete/package`. No scientific runner silently downloads inputs.

## 3. Optional fresh npm pipeline

Use a new output directory outside the repository, and verify the current ESE release inventory before execution. The root runner uses the ESE inventory when present and otherwise retains its legacy manifest behavior. Only this inventory selection was adapted for integration; scientific stages and algorithms are unchanged.

```sh
python -B reproduce.py --out ../npm-numerical-run
python -B verification/check_results.py --run ../npm-numerical-run
```

The numerical path has 19 ordered stages and 128 retained-target checks. It replays retained complete assignments and computes bounds; it does not repeat the historical optimizer search or recover the original extractor. Historical evidence directories used by these stages remain runtime inputs and must not be deleted as obsolete logs.

For the additional historical figure stage, use another new output directory:

```sh
python -m pip install -r requirements-figures.txt
python -B reproduce.py --out ../npm-figures-run --figures
python -B verification/check_results.py --run ../npm-figures-run
```

This has 20 stages and 133 checks. Its retained figure data and 808-object sufficient witness are historical. The dedicated 802/803 check below supplies the exact current tie/reversal result; rendering from retained verified data does not rerun that analysis.

## 4. Dedicated npm sensitivity and overlap checks

After obtaining the pinned npm graphs, run each check into a new external directory:

```sh
python -B revision_validation/domain_sensitivity/budget/check_ranking_budget.py --package-root . --graphs science/inputs/graphs --out ../npm-budget-run
python -B revision_validation/domain_sensitivity/compare_results.py --experiment budget --actual ../npm-budget-run
python -B revision_validation/domain_sensitivity/population/audit_open_population.py --package-root . --graphs science/inputs/graphs --out ../npm-population-run
python -B revision_validation/domain_sensitivity/compare_results.py --experiment population --actual ../npm-population-run
```

The budget checker covers all 100 graphs, complete missing-object assignments, and the matching/cover certificate. Its comparison checks three result JSON files apart from elapsed-time fields. The complete retained assignments are [COMPLETE_ASSIGNMENTS.json](../revision_validation/domain_sensitivity/budget/results/COMPLETE_ASSIGNMENTS.json). The population check reads the retained fixed-domain classification in `observed_run/majority/current/CURRENT_MAJORITY_300.json` and checks the explicitly enlarged domain separately.

The synthetic overlap check does not need empirical input downloads:

```sh
python -B revision_validation/bundle_overlap/check_overlap_stress.py --package-root . --out ../npm-overlap-run
```

Optional figure rendering, with Matplotlib installed, uses `python -B revision_validation/rank_figure/render_rank_figure.py --package-root . --out ../npm-rank-figure`. It renders retained verified results. Consult the existing [domain README](../revision_validation/domain_sensitivity/README.md) and [figure instructions](../revision_validation/rank_figure/README.txt).

## 5. Check supplied N/C certificates against pinned raw inputs

Use Linux with Python 3.10+ and `/proc` for resource-supervised N/C execution. Obtain the two exact files listed in [pins.json](../additional/reference/inputs/pins.json), in a separate input root containing `inputs/sourcecred__cred.graph` and `inputs/1Hive__pollen.graph`. Verify length and SHA256; source names alone do not identify inputs.

The following shell blocks start in `additional/` (from the repository root, run `cd additional`). To explicitly download only these two pinned sources, replace the input-root placeholder with a directory outside this checkout and run:

```sh
export INPUTS="/path/to/separate-input-root"
python -B - <<'PY'
import hashlib
import json
import os
from pathlib import Path
from urllib.request import urlopen

package = Path("reference").resolve(strict=True)
repository = package.parent.parent
input_root = Path(os.environ["INPUTS"]).expanduser().resolve()
if input_root == repository or repository in input_root.parents:
    raise SystemExit("Choose an input root outside this repository")
pins = json.loads((package / "inputs/pins.json").read_text())["inputs"]

def check(data, pin):
    if len(data) != pin["bytes"] or hashlib.sha256(data).hexdigest() != pin["sha256"]:
        raise SystemExit("Input length/SHA256 mismatch: " + pin["path"])

pending = []
for pin in pins:
    target = (input_root / pin["path"]).resolve()
    if input_root not in target.parents:
        raise SystemExit("Input destination escapes the input root")
    if target.exists():
        check(target.read_bytes(), pin)
    else:
        pending.append((pin, target))

# Inspect every existing input before downloading or writing a missing file.
for pin, target in pending:
    with urlopen(pin["url"], timeout=60) as response:
        data = response.read(pin["bytes"] + 1)
    check(data, pin)
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("xb") as output:  # Refuse an existing destination.
        output.write(data)
    check(target.read_bytes(), pin)
print("Verified both pinned N/C input files; no empirical methods executed.")
PY
python -B reference/reproduce.py verify-inputs --input-root "$INPUTS"
```

This step requires network access only for missing files. An existing wrong-hash file stops the step without replacement; downloaded bytes are checked before writing. Matching files are reused. The input directories and raw bytes stay outside the release. Acquisition is separate from a method run.

With `INPUTS` set to that verified directory, choose new `RUN` and `AUDIT` paths outside `PACKAGE` and `INPUTS`. Copying retained results creates a working copy for derived comparison/summary files; it is not a new scientific execution.

```sh
PACKAGE="$(pwd)/reference"
RUN="/path/to/new-retained-replay-copy"
AUDIT="/path/to/new-audit-output"
cp -R replay "$RUN"
python -B "$PACKAGE/reproduce.py" verify-package
python -B tools/check_final_classifications.py --root .
python -B "$PACKAGE/reproduce.py" verify-inputs --input-root "$INPUTS"
python -B tools/compare_records.py --package "$PACKAGE" --out "$RUN"
python -B tools/summarize_certificates.py --out "$RUN"
python -B tools/audit_certificates.py --package "$PACKAGE" --input-root "$INPUTS" --results "$RUN" --out "$AUDIT" --budget-seconds 600
```

N prior records support numerical bound/endpoint comparison. C prior CSV records support status, classification and increment comparisons; they do not retain historical numerical max-F values. New C endpoints are checked from the included assignments, families and packing certificates against pinned raw inputs. An audit must cover every expected case; a partial audit is not a whole-queue success.

After these commands, apply the [whole-queue acceptance checks](#7-check-whole-queue-completion) below. The comparison and audit tools can finish with exit code zero while recording a mismatch, failed case, or incomplete audit.

## 6. Optional fresh N/C reference execution

From `additional/`, set `PACKAGE` and `INPUTS` as above and select a different, nonexistent `RUN` directory. Do not use the retained-result working copy from step 5.

```sh
RUN="/path/to/new-reference-run"
python -B tools/replay_registry.py --package "$PACKAGE" --input-root "$INPUTS" --out "$RUN" --dry-run
python -B tools/replay_registry.py --package "$PACKAGE" --input-root "$INPUTS" --out "$RUN" --pilot
python -B tools/replay_registry.py --package "$PACKAGE" --input-root "$INPUTS" --out "$RUN" --resume
python -B tools/compare_records.py --package "$PACKAGE" --out "$RUN"
python -B tools/summarize_certificates.py --out "$RUN"
```

Use a new `AUDIT` and the independent audit command in step 5 afterward, then apply the [whole-queue acceptance checks](#7-check-whole-queue-completion). Pilot cases are fixed N-0001 and C-0001. Resume preserves every completed case, including failures; it does not silently retry for favorable results. The queue lock prevents concurrent writers, and untracked partial output requires investigation. `STOP_AFTER_CURRENT` stops admission of the next case without interrupting a certificate write.

The supplied full queue was produced by the fixed single-case CLI. The hardened queue wrapper has a two-case clean-output validation, not an independently completed second full queue. The retained [verification summary](../additional/results/VERIFICATION.json), [comparison](../additional/results/comparison.json) and [certificate summary](../additional/results/certificate_summary.json) accompany all case outputs. The original full-queue driver/admission log, complete per-case independent-audit log and full two-case pilot logs are not included. New execution uses a same-input one-pass schedule, not the historical controlled-study two-pass schedule or historical timing. See [execution-scope.md](execution-scope.md) and [the wrapper limits](../additional/tools/README.md).

## 7. Check whole-queue completion

Inspect the outputs of the run and audit just performed, not the repository's retained summary files. All of the following conditions are required for the full fixed queue:

| Output | Required fields |
|---|---|
| `RUN/comparison.json` | `replayed_cases = planned_cases = 1281`, `query_rows = 3843`, `mismatch_count = 0`, `mismatches = []`, `failed_cases = []`; `completion_states` contains precisely N/183 and C/1098, both with `all_complete = true`. |
| `AUDIT/state.json` | `full_case_universe = audited = passed = 1281`, `failed = 0`. An absent state file or smaller count is not a completed audit. |

With `RUN` and `AUDIT` still pointing to those outputs, this read-only check enforces the required fields:

```sh
python -B - "$RUN" "$AUDIT" <<'PY'
import json
from pathlib import Path
import sys

run, audit = map(Path, sys.argv[1:])
comparison = json.loads((run / "comparison.json").read_text())
state = json.loads((audit / "state.json").read_text())

def require(condition, message):
    if not condition:
        raise SystemExit("NOT COMPLETE: " + message)

require(comparison["replayed_cases"] == comparison["planned_cases"] == 1281,
        "comparison must cover all 1,281 cases")
require(comparison["query_rows"] == 3843, "comparison must cover all 3,843 queries")
require(comparison["mismatch_count"] == 0 and comparison["mismatches"] == []
        and comparison["failed_cases"] == [], "comparison contains a mismatch or failed case")
rows = comparison["completion_states"]
require(len(rows) == 2 and {(r["scenario"], r["all_complete"], r["count"]) for r in rows}
        == {("N", True, 183), ("C", True, 1098)}, "method stages are incomplete")
require(state["full_case_universe"] == state["audited"] == state["passed"] == 1281
        and state["failed"] == 0, "raw-input audit is incomplete or contains failures")
print("PASS: comparison and raw-audit records report complete 1,281-case coverage.")
print("This check read saved records; it did not execute methods or audit raw inputs.")
PY
```

These full-queue conditions intentionally do not pass after only the two-case pilot. Preserve incomplete or failed outputs and their logs; do not describe them as a successful full replay or retry failed scientific cases implicitly. The underlying evidence scope remains that described in [verification.md](verification.md).

# Verification levels and interpretation

The scientific claims rely on different evidence levels. A successful weaker check must not be described as completing a stronger one. Keep Python assertions enabled for all supplied checkers.

| Check | Entry point | Establishes | Does not establish |
|---|---|---|---|
| Current snapshot identity | `ESE_RELEASE_MANIFEST.json` and `verification/verify_ese_release.py` | Bytes and inventory of the declared local ESE snapshot, including manuscript identity recorded as provenance; platform-independent frozen-reference hash checks | That the same files have been uploaded or that scientific outputs are correct |
| Frozen additional package (Linux/WSL) | `python -B additional/reference/reproduce.py verify-package` | Frozen file inventory, hashes and fixed registry checks | Raw-input replay or exact endpoints |
| Retained npm targets | `python -B verification/check_results.py --run observed_run` | Recorded stage structure and 133 retained result targets (128 numerical and five figure checks) in supplied results | A fresh graph execution, original extraction or historical authors |
| Merged N/C classifications | `python -B additional/tools/check_final_classifications.py --root additional` | All 3,843 final-index rows agree with accepted saved evidence and historical comparison fields | Independent raw-input proof checking |
| Pinned input availability | Root `download_inputs.py --check-only`; additional `reference/reproduce.py verify-inputs --input-root ...` (Linux/WSL) | Exact required files and source bytes | Historical graph completeness or method correctness |
| Raw-input certificate audit | `additional/tools/audit_certificates.py` | Regenerated raw evidence and accepted complete assignments/families/packing certificates within its reported coverage | Historical scheduling, absent log reconstruction, or general theorem proofs |
| Fresh optional method execution | Root `reproduce.py`; additional `tools/replay_registry.py` | An actual new execution only if complete coverage and checks succeed | A rerun of historical optimizer search or byte-identical old witnesses |

Detailed commands, input acquisition and safe output-directory separation are in [reproduction.md](reproduction.md). Retained run scopes and unavailable detailed logs are described in [execution-scope.md](execution-scope.md).

The frozen additional CLI compares native relative-path strings with POSIX manifest keys. On native Windows, its `verify-package` path check fails on backslashes even when file bytes are unchanged. The frozen implementation is preserved. Use the platform-independent ESE release checker for native-Windows file/hash verification and Linux/WSL for the original additional CLI and empirical execution.

## Classifications and certificate scope

Read `additional/results/final_classifications.csv`, field `merged_final_classification`. The merge starts from L1's bound result and uses accepted oracle evidence when that bound is unresolved. For REP/COM, a verified bundle bound can certify a universal result; otherwise accepted complete witnesses for opposite truth values establish `variable`. Evidence insufficient for either conclusion leaves `unresolved`. Bundle exactness concerns the maximum REP/COM endpoint under the gate, not the entire interval or every query.

For example, N-0031's REP/COM anchor has F = -1 and an accepted assignment attains F = 0. The component's bound label remains unresolved, but these opposite query answers make the merged final classification variable. An isolated attained value without an opposite-answer completion would not suffice.

The final-index checker performs stored-record checks. Raw-input audits separately re-evaluate assignments and reconstruct families/certificates. N historical records support numerical comparisons; C historical records do not include historical numeric endpoint values and support only the fields they actually retain. New C endpoint evidence is independently raw-checkable rather than compared to invented historical numbers.

## Gates, failures and completeness

Do not collapse `pending_review`, `not_applicable_query`, `not_applicable_domain_limit`, `timeout`, `not_run_budget`, `not_run_prerequisite`, `unreviewed` or `error` into success or into each other. A zero process exit code alone is not a whole-case proof: inspect `all_applicable_stages_complete`, the individual method status, accepted payloads and complete planned coverage. The six original multi-author repositories retain their gate status after masking.

For an N/C full-queue comparison, the new `RUN/comparison.json` must have `replayed_cases = planned_cases = 1281`, `query_rows = 3843`, `mismatch_count = 0`, empty `mismatches` and `failed_cases`, and precisely two `completion_states`: N with 183 complete cases and C with 1,098 complete cases. For its independent raw-input audit, `AUDIT/state.json` must report `full_case_universe = audited = passed = 1281` and `failed = 0`. Missing files, a two-case pilot, or a smaller audit count do not meet these conditions. The comparison and audit tools can return normally even when their saved records report mismatches, failures or incomplete coverage. The [reproduction guide](reproduction.md#7-check-whole-queue-completion) provides a read-only acceptance command.

The distributed [verification summary](../additional/results/VERIFICATION.json), [comparison](../additional/results/comparison.json) and [certificate summary](../additional/results/certificate_summary.json) are retained aggregate receipts. All 1,281 case outputs are supplied, but the original full-queue driver/admission log, complete per-case independent-audit log and full two-case portable-pilot logs are not. A new comparison or audit must be assessed from its own output directory; retained summaries do not certify an unexecuted new run.

Missing input files or a failed hash are input/integrity failures, not negative answers to research questions. A successful comparison of retained outputs is not a new empirical execution. Complete finite enumeration can establish exact instance-specific results over its fully declared domain; a finite set of synthetic constructions cannot replace a general mathematical proof.

## Historical inventories

### Retained npm checks formerly described in Appendix A

These quantities describe pre-existing checks, not new executions during this migration:

- [Structure census](../observed_run/validation/structure.json), field `missing_comments_with_missing_parents`, records 139 missing Comments whose parents also have missing authors. The reconstructed independent checker is [validation/run.py](../validation/run.py); its [summary](../observed_run/validation/summary.json) states its validation scope and the historical test specification it does not restore.
- [Cross-graph identity receipt](../observed_run/identity/RECEIPT.json) records 3,037 missing-object occurrences with 3,037 distinct full native addresses, no repeated missing native object, and no missing object recorded as known in another graph. [check_crossgraph_identity.py](../science/code/check_crossgraph_identity.py) implements this check. This supports combining per-project assignments in the declared completion domain; overlapping accounts do not impose an unstated historical-person constraint across distinct objects.
- The pre-migration manuscript Appendix A reports 652 object-centric certificate replays per T/P predicate (1,304 total), with 20 BOT-valued assignments per model mapped outside the USER population. This migration preserves that reported scope but has not independently recounted those two quantities from a distinct retained counter. The object-centric role interpreter is [object_evaluator.py](../science/code/object_evaluator.py); retained T/P sensitivity evidence is under [predicate_sensitivity/](../science/reference/prior_core/predicate_sensitivity/), and the broader retained independent structure-budget verification is [VERIFICATION_SUMMARY.json](../observed_run/majority/historical/fresh/prior_core/VERIFICATION_SUMMARY.json). Their different check counts must not be substituted for the reported 652/1,304 figures.
- The separate [overlap RESULTS.json](../revision_validation/bundle_overlap/run/RESULTS.json) and [construction description](../revision_validation/bundle_overlap/README.md) retain 646 synthetic fixtures, 318,481 complete assignments, 955,443 R/T/P replays and 1,292 T/P compiler checks. Account, typed-supply and size-only relaxations are loose in 577, 576 and 233 fixtures, respectively; maximum typed/size-only gaps are two/one. Raw fixture graphs and attaining assignments remain with the results. These counts describe this finite design, not population prevalence or a new gap in the empirical parent-type refinement.

### Manifest boundaries

Root `MANIFEST.json` and `RELEASE_MANIFEST.json`, existing nested npm manifests and document-bound legacy checkers preserve their original publication/provenance meaning. The integrated ESE README and added modules are bound by the new ESE inventory. Do not rewrite historical receipts to make an old document hash appear current, and do not interpret a documented old-manifest mismatch caused by integration as a changed mathematical result. The frozen `additional/reference/MANIFEST.json` remains unchanged and rejects extra files inside its directory.

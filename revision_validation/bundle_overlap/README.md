# Controlled bundle-overlap check (2026-10-24)

This is an additional synthetic finite check for review comment W1. It does not change or re-run the 100-project scientific corpus, and it is not evidence of an empirical gap between refined parent-type capacity and the corpus REP/COM endpoints.

## Construction and exact enumeration

For each missing-Comment count `m = 1, ..., 4`, generate every family of 1–3 **distinct, nonempty** subsets of those Comments. Each subset belongs to one counted candidate account, which reacts to exactly its Comments. Every Comment has the same known Issue parent. A separate counted account owns that Issue and a known unmerged Commit, so it remains DEV–REP. All accounts are observed USERs, with no BOTs. Missing authors range over all counted accounts (including the fixed owner) and the external category. Unused Comments remain legal assignment resources.

At the all-external anchor, each candidate is CHE-only. It becomes COM-only exactly when it receives every Comment in its reaction subset. The fixed owner can never be COM-only or REP-only. Therefore the REP/COM objective `F = #COM-only - #REP-only` equals the number of mutually compatible candidate bundles selected. All R/T/P role routes coincide for this controlled graph family: other-Issue Comments produce COM, own-Issue Comments produce REP, and every account is a USER.

The checker writes and reads every fixture as a SourceCred-shaped raw JSON graph. It reuses `science/code/injective_raw.py` for full R/T/P role replay. For each fixture it exhaustively enumerates all author assignments and, separately, all candidate selections, retaining only disjoint bundle selections. It verifies the exact endpoint and a lifted complete author-assignment witness. It also calls `science/bundle_endpoints/build_tp.py` for T and P and checks that the returned minimal columns are exactly the expected reaction bundles. It does not claim an independent replacement for the archived role interpreter, a formal proof, or full pipeline validation.

## Bounds compared

All anchors have `F = 0`. The compared upper bounds are:

1. Account relaxation: number of candidate accounts `n`.
2. Typed-supply relaxation: `min(n, m)`.
3. Size-only capacity: largest `k` for which the sum of the `k` smallest bundle cardinalities is at most `m`; this retains bundle sizes but drops object-incidence conflicts.
4. Exact endpoint: maximum number of pairwise disjoint candidate bundles, cross-checked against exhaustive complete-author replay.

The size-only capacity is a deliberately stated synthetic relaxation. It should not be relabeled as the empirical refined parent-type formula.

## Generated results

The run completed with **PASS**:

- **646** synthetic graph fixtures.
- **318,481** complete author assignments, or **955,443** R/T/P assignment replays.
- **1,292** T/P compiler fixture checks.
- Account relaxation exceeds the exact endpoint in **577** fixtures.
- Typed-supply relaxation exceeds the exact endpoint in **576** fixtures; maximum gap **2**.
- Size-only capacity exceeds the exact endpoint in **233** fixtures; maximum gap **1**.
- Every exact packing optimum agrees with exhaustive raw role replay in all three models, and every lifted optimum witness is legal and attaining.

| Missing Comments | Candidates | Fixtures | Assignments | Typed-supply slack | Size-only slack |
|---:|---:|---:|---:|---:|---:|
| 1 | 1 | 1 | 3 | 0 | 0 |
| 2 | 1 | 3 | 27 | 0 | 0 |
| 2 | 2 | 3 | 48 | 2 | 0 |
| 2 | 3 | 1 | 25 | 0 | 0 |
| 3 | 1 | 7 | 189 | 0 | 0 |
| 3 | 2 | 21 | 1,344 | 15 | 6 |
| 3 | 3 | 35 | 4,375 | 34 | 9 |
| 4 | 1 | 15 | 1,215 | 0 | 0 |
| 4 | 2 | 105 | 26,880 | 80 | 36 |
| 4 | 3 | 455 | 284,375 | 445 | 182 |

The counts describe this enumerated design, not a probability distribution or prevalence estimate. Source/script SHA256 hashes, each fixture's graph hash, exact endpoint, histogram, and attaining complete assignment are in `run/RESULTS.json`; raw fixture graphs are in `run/graphs/`.

One concrete conflict is `fixture_0374`: four Comments and three candidate bundles `{0,1}`, `{0,2}`, `{0,3}`. Account and typed-supply bounds are 3; size-only capacity is 2; the exact endpoint is 1 because every pair competes for Comment 0. All 625 author assignments were replayed per model: 550 attain 0, and 75 attain 1. Assigning Comments 0 and 1 to candidate 1, and the other two externally, attains the endpoint.

## Reproduce

From the reproduction package root, using Python 3.10 or newer with only its standard library:

```text
python -B revision_validation/bundle_overlap/check_overlap_stress.py --package-root . --out ../new-overlap-run
```

The output directory must be absent or empty and outside the reproduction package. The initial run used the bundled Python runtime. No network or empirical inputs are needed. The script uses explicit `--package-root` resolution; the two source dependencies remain under that directory. `run/` is the retained 2026-10-24 synthetic run and is separate from the older corpus `observed_run/`.


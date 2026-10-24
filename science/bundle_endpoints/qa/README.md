# Delivery checks

`ACCEPTANCE.json` is the completed standard-library acceptance harness result. It records source hashes, both 12-file canonical regressions, input preservation, restricted-access read counts and individual rejection cases. The four full baseline runs use `PYTHONHASHSEED=111`; all four relocated runs use `PYTHONHASHSEED=222`, with Python 3.12.14.

The relocated minimal package contains only the four endpoint programs, input manifest, 100 graph files and the test access wrapper. Reference CSVs, precomputed census, prior outputs and development reports are absent. Its source tree is copied byte-for-byte, made read-only, and remains hash-identical after execution. These are independent byte copies, not hard links to original inputs.

`INPUT_BASELINE.json` records all 103 package input paths, sizes and hashes. The test harness also compares filesystem device/inode identities before and after testing; those machine-specific numbers are omitted from this portable record. The manifest SHA-256 is recorded separately in every endpoint run's `RUN_IDENTITY.json`.

`FIXTURE_RESULTS.json` summarizes the three independently authored illustrative checks. The matching/certificate validation is separate from these finite checks. Fixture counts are not claimed as a benchmark, and no new empirical graphs were introduced.

Negative cases include duplicate matching accounts and objects, a legal-domain but nonpositive matching pair, missing cover/assignment entries, an out-of-domain author, an attempted known-author override, false source identity, omitted T branches, fixed-bundle reuse/incompleteness and a T/P BOT recipient. The suite also rejects optimized Python for each program, corrupted/missing input files, existing nonempty output directories and output inside the input package. A failure is accepted by the harness only if it returns nonzero and produces no final independent-verification success summary.

The fixture suite separately retains counterexamples to unconditional parent-type capacity and role-label persistence claims. The empirical verifier computes its parent-type premise independently and never accepts a constructor's premise declaration as evidence.

Actual execution logs contain local invocation paths and are deliberately not included in this portable directory. To generate local logs and commands in a new location, run the documented acceptance command; it emits `ACTUAL_COMMANDS.json`, stdout/stderr logs and all regenerated certificates under the supplied output root. Prior research scripts and results were separately re-hashed unchanged; they are not runtime inputs to this module.

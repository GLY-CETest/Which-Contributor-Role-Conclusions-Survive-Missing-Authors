# Author-domain sensitivity and exact ranking budget

These checks use the same 100 pinned empirical graphs as the main reproduction
package. They provide additional complete assignments and explicit bounds for
the domains described below. They do not estimate missingness probabilities,
recover historical authors, or change the retained `observed_run/` artifacts.

| Check | Domain | Verified result |
|---|---|---|
| Minimum ranking budget (`budget/`) | Original fixed R accounts plus external | A tie between COM-CHE and REP-CHE needs exactly 802 internally assigned objects; their strict fourth/fifth exchange needs exactly 803. |
| Commit-only sensitivity (`budget/`) | Only missing Commits may go to original R accounts; all other missing objects remain external | The maximum REP-CHE minus COM-CHE count is -85, so that pair cannot reverse. |
| New-account sensitivity (`population/`) | Original accounts, at most one fresh USER slot per missing object, and external; arbitrary grouping among slots is permitted | R/T/P each have 70 always-positive, 17 variable, and 13 always-nonpositive strict-singleton-majority projects. |

The new-account check also replays one particular completion: every missing
unmerged Commit goes to a distinct fresh USER and every other missing object
stays external. This adds 2,493 DEV-only accounts, puts DEV-only fourth in each
pooled configuration ranking, and gives 87 majority projects in each model.
These are attained counts for that completion, not universal rank endpoints.

Budget JSON uses role-bit masks: DEV=1, REP=2, MER=4, REV=8, COM=16, CHE=32.
Thus COM-CHE is 48 and REP-CHE is 34. `REA` in the retained envelope CSV is the
same role as CHE. Population JSON uses alphabetically ordered role labels, so
`CHE-COM` denotes the same configuration as COM-CHE. Roleless profiles are mask
0 or `NONE` and are excluded from configuration ranks.

## Run from the package root

Use Python 3.10 or newer, its standard library, and assertions enabled. Do not
use `-O`, `-OO`, or `PYTHONOPTIMIZE`. Obtain the pinned inputs using the package's
documented `download_inputs.py` workflow first. Neither checker downloads files.

```sh
python -B revision_validation/domain_sensitivity/budget/check_ranking_budget.py --package-root . --graphs science/inputs/graphs --out ../new-ranking-budget-run
python -B revision_validation/domain_sensitivity/population/audit_open_population.py --package-root . --graphs science/inputs/graphs --out ../new-population-run
python -B revision_validation/domain_sensitivity/compare_results.py --experiment budget --actual ../new-ranking-budget-run
python -B revision_validation/domain_sensitivity/compare_results.py --experiment population --actual ../new-population-run
```

Each output directory must be new and outside the reproduction package. Use a
different directory for every run. Absolute paths are accepted for the script,
`--package-root`, `--graphs`, and `--out`, so no particular working directory is
required. Quote paths containing spaces. Imported local modules do not create
bytecode caches.

Both checkers verify all 100 graph byte lengths and SHA256 hashes. The budget
checker reads `science/INPUT_GRAPHS.json`; the population checker reads
`EXPECTED_SCIENTIFIC_INPUTS.json`. They read the same graph files. The budget
check uses a new actor-oriented implementation and the unchanged
`science/code/object_evaluator.py`, comparing every R account profile in six
complete assignment worlds. The population check uses that retained evaluator
for R/T/P and checks every old and fresh account in its constructed completion.

`compare_results.py` compares every distributed result JSON structurally. It
ignores only the budget result's elapsed `seconds`; script and dependency
hashes, assignments, counts, and all other fields must match exactly. Runtime
depends on the environment and is not a scalability benchmark.

## Retained results and dependencies

- `budget/PROOF_AND_RESULTS.txt` gives the matching-based charging proof,
  attaining constructions, and the exact Commit-only bound.
- `budget/results/RESULTS.json` records the budgets, histograms, and hashes.
- `budget/results/DOUBLE_GAIN_EDGES.json` lists all five singleton double-gain
  object/account pairs. Their matching and vertex cover both have size five.
- `budget/results/COMPLETE_ASSIGNMENTS.json` covers every missing object in
  every graph for the 803-object, 802-object, and Commit-only completions.
- `population/README.md` defines the enlarged domain, proves its bounds, and
  explains the retained fixed-domain witness dependency.
- `population/results/SUMMARY.json` records the R/T/P classifications, rankings,
  input-field inventory, and hashes.
- `population/results/PROJECTS.json` and `ALL_MODEL_PROJECTS.json` record the
  graphwise R and R/T/P statistics, respectively.
- `population/results/ASSIGNMENTS.json` records each fresh account assignment;
  every unlisted missing object is explicitly external by default.

The budget construction starts from, but never overwrites,
`observed_run/canonical/runtime/CANONICAL_QUOTA_CONSTRUCTION.json`, the original
808-object witness. It also checks recomputed account envelopes against
`science/reference/independent_typed/per_account_envelopes.csv`.
The population classification incorporates the previously verified fixed-domain
variable witnesses referenced by
`observed_run/majority/current/CURRENT_MAJORITY_300.json`; it does not replay all
those historical countermodels here. Its new completions are fully replayed.

## Interpretation and anonymity

The domain restrictions are stated assumptions. A missing AUTHORS edge and a
Commit type alone do not identify a deletion, email-linking, or extraction
mechanism. Historical evidence could justify further restrictions, which would
need their own verification.

Native SourceCred object addresses, source repository names, and source account
addresses are retained as public-data evidence needed to locate certificate
objects in the pinned inputs. They identify entities in the original research
corpus, not the authors of this submission. Fresh account indices are synthetic
labels local to a graph, not recovered identities. These materials contain no
local filesystem paths or author-identifying release metadata.

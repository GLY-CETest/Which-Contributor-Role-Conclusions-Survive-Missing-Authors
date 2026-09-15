# EBCE reproducibility materials — anonymous peer-review release

This is a **pseudonymized reproducibility package** prepared for anonymous peer
review of the current EBCE manuscript. The peer-review copy is available at
<https://anonymous.4open.science/r/ebce-reproducibility-materials-B452/>. It is
not approved as an unrestricted data release. The included software is supplied
under the Apache License 2.0 in `LICENSE`; no separate data license is granted
unless one is explicitly identified for a data file.

The package supports decisions and analyses **from retained frozen developer
inputs onward**. It does not reconstruct raw platform collection, identity
resolution, event semantics, normalized dimension scores, or the original
function-specific evidence gates. See [the scope statement](docs/REPRODUCIBILITY_SCOPE.md).

## Quick start

Use Python 3.12. Numerical regression was tested with NumPy 2.3.5 and 2.5.0;
the complete isolated analysis-and-plotting run used NumPy 2.5.0.
Dependencies contain no cloud services and execution requires no network.
Installation, if needed, downloads normal Python packages:

```sh
python -m venv .venv
# Activate the environment using the command appropriate to your operating system.
python -m pip install -r requirements.txt
python -B run_all.py
```

To regenerate Figures 3–7 and supplementary Figures S1/S2 as well:

```sh
python -m pip install -r requirements-figures.txt
python -B run_all.py --with-figures
```

The optional figure requirements pin the full tested plotting environment and
upgrade NumPy to 2.5.0 if the numerical-only environment uses 2.3.5.

Alternatively run `python -B plotting/run_figures.py` in a separate plotting
environment. See [plotting/README.md](plotting/README.md). Figures 1 and 2 are
conceptual drawings, not computed results; they are deliberately not modified or
included as new generated artifacts. The main manuscript remains separate.

Outputs are written beneath `outputs/`. Re-running replaces only generated
outputs, not inputs, specifications, or expected results. The entry point checks
the release inventory and all input hashes, runs unit tests, reconstructs the
frozen decision layer, runs the diagnostics, and compares results with stored
references. A nonzero exit means verification failed; do not treat partial
outputs as a passed run. Do not execute with Python's `-O` option, which disables
assertions used by the retained analysis scripts.

## Start with these files

| Location | Purpose |
| --- | --- |
| `data/` | 13,501 frozen developer rows; 72-case Phase 1 coding and case linkage; 720 per-function judgments; Phase 2 secondary coding; proxy counts and fixed folds |
| `specification/` | Original frozen construct and initial parameters, holdout protocol, and a clearly marked coded-vector derivation record |
| `src/` | Frozen decision functions, input verification, summaries, and current post-hoc analysis code |
| `expected/` | Pseudonymized official output and historical aggregate references; these are comparison targets, not new observations |
| `plotting/` | Portable versions of the existing Matplotlib scripts and figure-input checksums |
| `tests/` | Algorithm and input-integrity checks |
| `outputs/` | Generated tables, figures, and a run report; safe to regenerate, excluded from the immutable release inventory |
| `verification/` | Dated local acceptance evidence; not an ethics or disclosure approval |
| `RELEASE_MANIFEST.json` | SHA-256 inventory of versioned files, excluding itself and generated outputs |

Use [RESULT_MAP.md](docs/RESULT_MAP.md) to locate evidence for manuscript results,
[DATA_DICTIONARY.md](docs/DATA_DICTIONARY.md) for coding conventions, and
[PROVENANCE.md](docs/PROVENANCE.md) for transformations and historical boundaries.

## Important interpretation points

- `canonical_developer_id` is a compatibility column name. Its values here are
  random replacement tokens; the original identifiers and crosswalk are absent.
- Exact counts and score combinations remain potentially identifying. These
  files are **pseudonymized**, not certified anonymous. Restricted anonymous-review
  access may be more appropriate than unrestricted public access.
- Phase 1 is the retained valid blinded coding. Phase 2 is revealed-output
  secondary review. The two are not interchangeable.
- The full eligible set versus selected-profile comparison is a post-hoc
  diagnostic on the same 72 cases. It neither changes the frozen specification
  nor supplies new independent validation.
- Historical names such as `CONF`, `FunctionalGCS`, and `formal_*` are retained
  in code and data for numerical compatibility. Their interpretation follows
  the current manuscript, not a probability-of-correctness or ranking claim.
- Original file hashes in historical specifications refer to the controlled
  unredacted archive. Checksums in this package's manifest refer to the
  transformed files. They must not be substituted for one another.

## Release and attribution status

An anonymous peer-review copy is available at
<https://anonymous.4open.science/r/ebce-reproducibility-materials-B452/>. This
review release has no DOI or approved data license and should not be treated as
an unrestricted archival data release. The included software is supplied under
the Apache License 2.0; data permissions remain separate. Do not publish the
complete author archive, the private build audit, or an existing repository's
history with this folder.

The packaging, documentation, portable input adapters, and supplementary checks
were prepared with AI assistance. Retained source algorithms and numerical
outputs were checked against the designated archive. Authors must review and
take responsibility for this peer-review package and any later release; this note does not substitute for
the manuscript's own disclosure and ethics requirements.

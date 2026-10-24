# Which Contributor-Role Conclusions Survive Missing Authors?

## Anonymous review artifact

This repository accompanies the current WWW 2027 manuscript in `paper.pdf`.
Its SHA256 identity is recorded in `RELEASE_MANIFEST.json`. It contains the
R/T/P role evaluators, retained empirical results, complete author assignments,
matching and resource certificates, manuscript sources, and the separate
646-graph synthetic overlap validation. See [CLAIM_MAP.md](CLAIM_MAP.md) for
the correspondence between paper claims and executable evidence.

This is a **code-plus-pins** release. The original 100 graph snapshots and
aggregate source tables are obtained separately: 102 unique files at 103
required paths. Their fixed URLs, lengths and SHA256 hashes are included.
The package makes no claim to recover the original historical authors.

## Quick verification without downloading inputs

Use Python 3.10 or newer, with assertions enabled. The numerical code uses the
standard library. From the repository root, run:

```sh
python -B verification/verify_current.py
python -B -m unittest discover -s tests -p 'test*py' -v
```

The first command checks the distributed files, paper binding and 133 retained
result targets. The second runs 42 focused regression tests. These checks
validate the supplied records; they do **not** rerun the empirical graphs.
Do not use Python `-O`, `-OO`, or `PYTHONOPTIMIZE`.

## Reproduce the empirical results

The following commands explicitly acquire the pinned public inputs, then
execute the numerical pipeline without plotting:

```sh
python -B download_inputs.py
python -B download_inputs.py --check-only
python -B reproduce.py --out ../run-numerical
python -B verification/check_paper_results.py --run ../run-numerical
```

Downloading requires network access. All acquired files must match the pins;
the downloader rejects mismatches and does not overwrite differing files.
Before downloading, `--check-only` exits with code 2 when inputs are absent;
this is an expected incomplete-input status, not a successful reproduction.
The runner does not download inputs implicitly. Verified inputs from an
existing complete package can instead be supplied using
`python -B download_inputs.py --from-package /path/to/complete/package`.

The output directory must be **new and outside this repository**. Choose a
different directory for each run; existing output directories are rejected.
Numerical reproduction has 19 ordered stages and 128 result checks.

For figures, install the optional plotting dependency and use a separate run:

```sh
python -m pip install -r requirements-figures.txt
python -B reproduce.py --out ../run-with-figures --figures
python -B verification/check_paper_results.py --run ../run-with-figures
```

This mode has 20 stages and 133 checks. The additional five checks concern
figure data; numerical checks remain required in both modes. Figure 2 is
generated from checked results. Figure 1 is a constructed illustration in the
manuscript sources. Installing plotting dependencies is separate from the
scientific pipeline.

## Reproduce the synthetic overlap validation

This independent entry point needs no empirical input download:

```sh
python -B revision_validation/bundle_overlap/check_overlap_stress.py --package-root . --out ../run-overlap
```

The finite construction contains 646 graphs, 318,481 complete assignments,
955,443 R/T/P replays and 1,292 T/P compiler checks. The retained results and
attaining assignments are in `revision_validation/bundle_overlap/run/`.
The experiment is separate from the empirical corpus and is not a performance
benchmark or an independent formal proof. Refined parent-type capacity and
exact REP/COM endpoints coincide on the empirical corpus.

## Manuscript and version provenance

Editable LaTeX is in `manuscript/`; compile it separately from numerical work:

```sh
cd manuscript
latexmk -pdf -interaction=nonstopmode -halt-on-error -outdir=build main.tex
```

TeX Live with the ACM class and its dependencies is required. Local font maps
are optional; compilation never installs system packages. TeX/font versions
may change pagination. The supplied PDF is the version bound by the release
manifest. Anonymous access details in the manuscript remain pending until
an actual review endpoint is established; this README does not claim a URL.

The retained empirical run completed 20 stages on 2026-10-23 in its recorded
Linux environment. Its historical f738 paper binding remains in the original
receipts. The current PDF has a separate binding in `RELEASE_MANIFEST.json`.
Rechecking retained outputs is not a fresh empirical execution. Revision
provenance and local validation scopes are in `verification/`.

## Portability and distribution

- On Windows, use a short checkout/output location, such as `C:/r/artifact`
  and `C:/r/run`. Nested historical evidence paths can exceed traditional
  path-length limits in a deep extraction directory. Run the integrity check
  immediately after extraction to detect missing files.
- `.gitattributes` disables newline conversion so Git preserves the bytes
  covered by SHA256 manifests. Keep this file when uploading or cloning.
- `.gitignore` excludes downloaded raw inputs, caches and local TeX builds.
  The retained `observed_run/` files are evidence and must be included.
- Tests copy report fixtures into the system temporary directory. Restricted
  environments must provide a writable `TEMP`/`TMP` (Windows) or `TMPDIR`.
- The release ZIP excludes Git metadata and history. A local checkout may retain
  its own Git history and remote configuration; those are outside the release
  inventory and anonymity scan. Verify the actual anonymous repository URL and
  any exposed commit history separately.

Public project/account/object identifiers needed for scientific verification
and third-party bibliographic/template attribution are retained. An anonymous
author presentation is not a claim that the underlying public project data
are unlinkable. See [DATA_RIGHTS.md](DATA_RIGHTS.md) and
[LICENSES.md](LICENSES.md) for source and licensing boundaries.

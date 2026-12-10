# Missing Authors and Contributor-Role Conclusions: Reproduction Materials

This checkout contains the published-npm audit and the additional natural-missingness (N) and controlled-masking (C) evaluation. Scientific snapshot **`ese-appendix-2026-11-16`** supplies the evidence for the manuscript checked on 2026-12-10. Documentation revision **`docs-2026-12-10-1`** aligns the evidence navigation with that manuscript. The [release inventory](ESE_RELEASE_MANIFEST.json) identifies the separately supplied manuscript source and PDF by SHA256 and records the preceding documentation revision.

The public entry point is the [anonymous replication repository](https://anonymous.4open.science/r/Which-Contributor-Role-Conclusions-Survive-Missing-Authors/). This package provides analysis code, retained results, complete author assignments, certificates, validation materials, and supplementary technical documentation. Raw graph snapshots and source aggregate tables are acquired separately from the pinned sources described in the [input contract](docs/input-contract.md).

## Start here

- [Artifact index](docs/artifact-index.md): evidence locations and the two study components.
- [RQ1–RQ4 evidence map](docs/rq-evidence-map.md): current ESE questions, result sections, tables/figures, evidence files and checking routes.
- [Results catalog](docs/results-catalog.md): result tables, complete assignments, certificates and query accounting.
- [Reproduction instructions](docs/reproduction.md): retained-output checks, pinned inputs and optional fresh executions.
- [Execution scope](docs/execution-scope.md): historical executions, the supplied 1,281-case replay, and what the portable wrapper was actually tested on.
- [Input contract](docs/input-contract.md) and [masking protocol](docs/masking-protocol.md): fixed populations, author domains, applicability gates, seeds and deterministic masking.
- [Verification guide](docs/verification.md): how to distinguish a file check, a numerical comparison and a raw-input certificate check.
- [Supplementary analysis](docs/supplementary-analysis.md): extended non-coding and ranking constructions.
- [Historical archives and documentation corrections](docs/historical-archives.md): old WWW sources, document-bound checkers, frozen paths and superseded instructions.

## Repository layout

The original npm package remains at the **repository root**: `science/`, `observed_run/`, `canonical/`, `revision_validation/`, `verification/`, and the root runners. There is no additional `original/` prefix. The added `additional/` directory contains the frozen reference implementation, complete N/C replay outputs, final classification index and portable orchestration tools. Raw graph snapshots and source aggregate tables are obtained separately from their fixed URL/length/SHA256 pins; they are not redistributed here.

The original npm input set has 103 required paths representing 102 unique files, including 100 graph snapshots. The additional evaluation uses two pinned source snapshots, 61 repository slices, 366 masks, 1,281 model cases and 3,843 query results.

## Quick checks without downloading raw inputs

Use Python 3.10 or newer with assertions enabled. From the repository root:

```sh
python -B verification/verify_ese_release.py
python -B verification/check_results.py --run observed_run
python -B additional/tools/check_final_classifications.py --root additional
```

These commands check the ESE inventory and unchanged additional reference package, retained npm numerical targets, and merged final classifications. They do not execute the empirical methods or independently replay complete assignments against raw graphs. For N/C conclusions, read `additional/results/final_classifications.csv`, column **`merged_final_classification`**; an individual method's bound classification may omit accepted opposite-answer witnesses. Do not use `-O`, `-OO`, or `PYTHONOPTIMIZE`.

The original `additional/reference/reproduce.py verify-package` command is available on Linux/WSL. Its frozen native-Windows path comparison fails on backslashes against POSIX inventory keys; the ESE release checker provides platform-independent file/hash verification without changing frozen scientific code.

## Version and distribution boundaries

`MANIFEST.json`, `RELEASE_MANIFEST.json`, legacy verification receipts and the TeX sources in `manuscript/` identify the earlier npm/WWW package. Their dates, old URLs and paper hashes are historical records, not current ESE submission metadata. The ESE manuscript is supplied separately; `ESE_RELEASE_MANIFEST.json` records its title and source/PDF identities. The [historical claim map](CLAIM_MAP.md) retains old presentation numbering; use the [RQ evidence map](docs/rq-evidence-map.md) for current ESE numbering.

Use the ESE inventory for this combined release. Legacy root inventories no longer match edited navigation documents and newly integrated materials; the old `verification/verify_current.py` and `verification/check_paper_results.py` also require a historical `paper.pdf` that is not distributed here. They are not current verification commands. In contrast, internal scientific inventories, including `science/PACKAGE_MANIFEST.json` and `additional/reference/MANIFEST.json`, remain unchanged and their checks still apply. A mismatch in a frozen scientific file must be investigated, not dismissed as a documentation change. See the [archive boundaries and corrections](docs/historical-archives.md).

The ESE inventory and provenance distinguish retained records from newly performed checks. This documentation revision updates the repository entry points, manuscript identities, and figure/table references. Scientific code and retained evidence are unchanged; the revision does not constitute a new scientific execution or recovery of historical authors.

Keep `.gitattributes` to preserve bytes covered by SHA256 manifests. Use a short checkout path on Windows because some historical evidence paths are long. Downloaded inputs, caches and new run directories must stay outside the release inventory. Additional empirical execution requires Linux with `/proc`; see the reproduction guide for separate package/input/output directories.

Licensing is component-specific: the imported additional software carries its existing [MIT notice](additional/LICENSE) and [scope statement](additional/LICENSE_SCOPE.md); this does not relicense the older npm component, datasets or third-party material. See [LICENSES.md](LICENSES.md), [DATA_RIGHTS.md](DATA_RIGHTS.md), and the source/input pins.

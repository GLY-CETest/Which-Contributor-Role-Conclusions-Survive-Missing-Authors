# Data sources and distribution scope

This anonymous-review artifact contains the published-npm audit and the additional natural-missingness (N) / controlled-masking (C) evaluation. It follows the existing code-plus-pins distribution: raw upstream graphs and original source tables are obtained separately, while fixed input identities, code, retained results and verification evidence are provided.

## Fixed upstream sources

| Study | Upstream source | Fixed commit | Input identity and acquisition records |
|---|---|---|---|
| Published-npm audit | [SOM-Research/NonCodingRoleAnalysis-NPMPackages](https://github.com/SOM-Research/NonCodingRoleAnalysis-NPMPackages) | `987c7e9bc19b46144c4e31ee3c1070b39ce7e454` | [INPUT_DOWNLOADS.json](INPUT_DOWNLOADS.json), [science/INPUT_GRAPHS.json](science/INPUT_GRAPHS.json) and [EXPECTED_SCIENTIFIC_INPUTS.json](EXPECTED_SCIENTIFIC_INPUTS.json) |
| Additional N/C evaluation | [1Hive/pollen](https://github.com/1Hive/pollen) | `32b9e66d6b8207e2b700d275b86ca029fe33c628` | [additional/reference/inputs/pins.json](additional/reference/inputs/pins.json) |
| Additional N/C evaluation | [sourcecred/cred](https://github.com/sourcecred/cred) | `b24916191925bf4014d5f4748ff08424d80f26c6` | [additional/reference/inputs/pins.json](additional/reference/inputs/pins.json) |

The pins record exact source URLs, byte lengths and SHA256 identities. Later repository versions or current default branches are not substitutes for the declared inputs.

## Acquiring the two modules' inputs

For the npm audit, run `python -B download_inputs.py` explicitly from the repository root, then `python -B download_inputs.py --check-only`. The input set contains 100 graph snapshots and two original aggregate tables: 102 distinct files at 103 required paths. An existing complete package may supply the same inputs through `--from-package /path/to/complete/package`. The downloader verifies identities and refuses differing replacements; scientific runners do not implicitly download data.

For additional N/C evaluation, obtain the two exact URLs listed in `additional/reference/inputs/pins.json`. Place the bytes under a separate input root as `inputs/1Hive__pollen.graph` and `inputs/sourcecred__cred.graph`, preserving that relative layout. On Linux/WSL, run `python -B additional/reference/reproduce.py verify-inputs --input-root /path/to/separate-input-root` from the repository root before empirical execution. The verification checks the declared sizes and SHA256 values. The raw graphs remain outside the distributed frozen reference directory.

Detailed commands, environments and output separation are in [docs/reproduction.md](docs/reproduction.md); population, slicing and masking conditions are in [docs/input-contract.md](docs/input-contract.md) and [docs/masking-protocol.md](docs/masking-protocol.md). Missing inputs or identity mismatches are input-availability failures, not negative answers to the research questions.

## Retained results, identifiers and rights

Analysis outputs and complete certificates retain public repository/account identifiers, native object addresses or source indices needed to verify the stated queries. They are not rewritten as invented identities and do not identify historical authors of naturally missing objects. The separate overlap fixtures are constructed data and are labeled accordingly.

Source attribution and existing third-party notices are retained. The additional module's imported software license has the scope stated in [additional/LICENSE_SCOPE.md](additional/LICENSE_SCOPE.md); the older npm files retain their existing notices. Numerical outputs, source datasets and assignment/certificate datasets are not automatically licensed as software. This integration grants no new blanket data-redistribution permission or upstream rights; the source terms remain applicable when obtaining the pinned inputs. See [LICENSES.md](LICENSES.md).

The current anonymous repository address is listed in [README.md](README.md). Preparing this local inventory or its documentation does not itself publish files to the hosting service; historical manuscript URLs remain provenance rather than the current access instruction.

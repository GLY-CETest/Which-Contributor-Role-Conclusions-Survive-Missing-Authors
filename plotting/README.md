# Reproduce the manuscript plots

This directory redraws Figures 3–7 and supplementary Figures S1–S2 from the supplied frozen plot-table snapshot. It does **not** collect source traces, resolve identities, rerun expert judgments, refit the historical proxy models, or independently validate those inputs. The repository's separate analysis commands address the downstream computations described in the root README.

## Run

From the repository root, after installing its Python dependencies:

```text
python -B plotting/run_figures.py
```

The command works from other working directories as well when the script's path is supplied. It uses the noninteractive Agg backend and requires no network connection. Outputs go to `outputs/figures/`:

- Seven vector PDFs and seven 600-dpi PNGs.
- Six round-tripped main-figure CSVs under `outputs/figures/plotted_data/`.
- `plot_verification.json`, recording input checksums, row counts, columns and data round-trip checks. No author filesystem paths are included.

An alternative destination can be selected with `--output-dir PATH`. To verify only the input snapshot, without importing Matplotlib or rendering figures:

```text
python -B plotting/run_figures.py --verify-only
```

## Figure-to-data mapping

All paths in the following table are relative to `expected/figures/`.

| Manuscript figure | Supplied plotting input | Scope |
| --- | --- | --- |
| Figure 3 | `figure3_evidence_qualification.csv` | Eight stage/outcome counts for the 13,501 attributed canonical developers; this is an aggregate funnel, not raw identity data. |
| Figure 4 | `figure4_a_primary_migration.csv` | Six destinations for the 2,038 initially A-primary developers. |
| Figure 5 | `figure5_architecture_comparison.csv` | Three statuses under each of two architectures, each with denominator 4,345. |
| Figure 6 | `figure6_function_time_summary.csv`, `figure6_persistence_values.csv` | Six group-level reportability summaries and 2,476 reported persistence values. The values file has only a group and numerical score; it has no actor identifier and is not a raw event table. |
| Figure 7 | `figure7_validation_metrics.csv` | Seventeen aggregate estimates and their supplied intervals. Panels A/B are Phase 1 comparisons. Panel C combines Phase 1 inter-reviewer diagnostics and Phase 2 revealed-output support, the latter being secondary evidence. |
| Figure S1 | `PROXY_MODEL_PERFORMANCE.csv` | Historical Stage 4 proxy-model aggregate estimates. The plotting command selects the published five-model comparison from this 21-row table; it does not refit these models. |
| Figure S2 | `THRESHOLD_SENSITIVITY_SUMMARY.csv` | The historical 14-scenario Stage 4 sensitivity aggregate table. The plotting command does not rerun its scenarios. |

The historical output names `figureE1.pdf/png` and `figureE2.pdf/png` correspond to **Figure S1** and **Figure S2**. They are retained to match the current supplementary LaTeX source. Figures 1 and 2 are conceptual diagrams, not outputs of these Matplotlib scripts; they are intentionally outside this plotting reproduction.

Two other tables in `expected/figures/`, `blinded_validation_reanalysis.csv` and `architecture_ablation_holdout.csv`, are numerical regression references used by the separate analysis programs. They are not extra plots and are not inputs to this plotting entry point.

## Provenance and unchanged content

The Figure 3–7 plotting tables are the numerical data saved with the manuscript's existing Matplotlib figures. The S1/S2 tables were extracted from the Stage 4 diagnostic package in the authoritative July 30 research archive; that archive's checksum was checked against its inventory during preparation. Only these numerical tables were included, not the enclosing private archives or reviewer workbooks.

The portable scripts retain the existing plotting instructions, sizes, fonts, color palette, labels and confidence intervals. The modifications replace private/local data-loading paths with repository-relative table inputs. `plot_data_manifest.json` locks the eight direct plotting inputs. Historical variable names and metric keys are retained for numerical traceability; for example, the saved key `Any overlap or joint stopping state` is displayed as `Nonempty overlap / both empty` in Figure 7.

During preparation, all seven regenerated PNGs were **byte-identical** to the current manuscript plotting previews in the tested environment. All six exported Figure 3–7 CSVs matched their input records cell for cell. Those checks establish faithful reproduction of the supplied figure snapshots, not independent validation of their underlying evidence.

## Dependencies and reproducibility limits

The rendering verification used Python 3.12.0, Matplotlib 3.11.0 and NumPy 2.5.0 on Windows. No other third-party Python package is directly imported by these plotting scripts. The main-figure style prefers Arial, then Helvetica, then DejaVu Sans; supplementary plots prefer Arial, then Liberation Sans, then DejaVu Sans. Matplotlib supplies DejaVu Sans as a fallback.

Different installed fonts, Matplotlib releases, graphics libraries and operating systems can change rasterization or PDF bytes without changing the plotted numbers. PDF metadata may also change across runs. Therefore data checksums and round-trip numerical equality are the portable correctness checks; PNG identity reported above applies to the tested environment only.

The plot tables omit original actor IDs, accounts, reviewer free-text, passwords and local author paths. The unlinked score distributions still derive from observed individuals; omission of direct identifiers is not a formal disclosure-risk guarantee. Publication permission and any required data-license/privacy decisions remain subject to the repository's release checklist.

# Reproducibility scope

## Status and purpose

This directory is the **pseudonymized package supplied for anonymous peer review** at <https://anonymous.4open.science/r/ebce-reproducibility-materials-B452/>. Availability through this review route does not establish approval for unrestricted redistribution, a persistent archival deposit, or resolution of residual identification risk. Independent access testing and the rights, consent, and ethics confirmations recorded in the release checklist remain separate requirements.

The package supports inspection and recomputation of decisions made from frozen developer aggregates. It is not a complete reconstruction from platform records to identities, events, variables, and scores. Random replacement identifiers provide pseudonyms within this package; they do not establish that detailed numerical records are anonymous.

For execution commands, file inventory, dependencies, and the results of the local verification run, use the package README and generated manifests. An input or reference table alone does not establish that every analysis using it has been rerun.

## Authority and derivation

The authoritative research source is the complete author archive assembled on 30 July 2026, retained by the authors as `EBCE_Complete_Research_Archive_20260730`. The shared reproduction package is a derived copy and is not an alternative source archive.

The package derives its analytical inputs from the original 13,501-row frozen developer table and specification, official deterministic outputs, the author-side holdout linkage, valid locked Phase 1 coding, and retained proxy counts and developer-level folds. Original identity mappings, reviewer workbooks, free-text notes, credentials, invalidated review returns, and raw platform traces are outside the shared package. The private source archive remains necessary for an authorized audit of extraction and original file identity.

Identifiers used for joins are replaced consistently across the included tables. This allows a selected evaluation case to be joined to its frozen developer fields without disclosing the original identifier in the package. The column name `canonical_developer_id` is retained for compatibility with the calculation code; its shared values are replacement pseudonyms, not the original canonical identifiers. The transformation manifest describes retained and removed fields and the source checks without distributing the original-to-pseudonym lookup or a reversible key.

Source checksums and shared-package checksums refer to different objects. Replacing identifiers, removing fields, or changing serialization produces new bytes and therefore a new checksum. A checksum verifies file identity; it does not establish historical blinding, participant consent, accuracy of identity linkage, or permission to redistribute the contents. Numerical comparison with the original source must be documented separately from checksum comparison.

### Included analytical materials

| Package location | Role |
| --- | --- |
| `data/developer_substrate.csv`, `specification/frozen_construct.json` | Derived frozen-input table and the historical decision specification. The source table had 65 fields; removed identity fields and replacement identifiers mean the shared table is not the original byte-for-byte table. |
| `expected/developer_results.csv` | Derived official-output reference for checking recomputed decisions. |
| `data/phase1_coded.csv`, `data/phase1_function_judgments.csv`, `data/holdout_specification.csv`, `data/holdout_mapping.csv` | Coded blind-review vectors, all 720 individual function judgments, frozen case outputs, and joins using replacement identifiers. |
| `specification/phase1_derivation_record.json` | Description of the build-time comparison with valid locked workbooks. It is not the original workbook lock manifest. |
| `data/proxy_counts.csv`, `data/fixed_proxy_folds.csv` | Frozen proxy counts and retained fold/outcome assignments for the implemented refits. |
| `data/phase2_revealed_coded.csv`, `expected/historical/phase2_metrics.csv` | Secondary revealed-output coding and historical reference metrics. The summary script recomputes the secondary point estimates separately from Phase 1. |
| `expected/historical/study1/` | Retained historical summaries and uncertainty tables for the initial construct diagnosis. These are not a release of original human coding. |
| `expected/diagnostics/` | Historical aggregate regression references, not substitutes for the analytical input tables. |

`data/INPUT_MANIFEST.json` records shared input paths, hashes, and shapes. Consult the plotting documentation for the separate historical tables used by figures; their presence does not establish that the original analysis behind every plotted value is executable here.

## What the package can and cannot support

The execution report determines which of the computations below passed in the delivered package. “From frozen inputs” means that archived dimension scores, evidence components, and function-gate decisions are accepted as inputs.

| Component | Reproducible scope | Boundary |
| --- | --- | --- |
| Frozen decision layer, 13,501 developers | Recompute CONF, shared qualification, function eligibility, selected B-F profiles, primary functions, composites, and temporal reportability from the released frozen fields. Compare retained outputs with reference results. | This does not reconstruct the raw evidence or the semantic and completeness decisions encoded in archived function gates. Counts are not substitutes for those gates. |
| Study 1 automated comparison | Recompute initial-to-revised assignments, migration, coverage, and rank summaries when their required frozen inputs and implementation are included. | These calculations hold the stored scores fixed. They do not recreate the development process that selected the construct or thresholds. |
| Study 1 human construct diagnosis | Inspect the historical aggregate summaries and uncertainty tables in `expected/historical/study1/`. | The package does not supply the complete original case-level development coding and evidence materials. It cannot regenerate the original human judgments or a complete case-by-case classification of rejection reasons. The A-assigned diagnostic subset has 23 cases; it is not the 26-case early pilot exclusion issue. |
| Study 2 valid Phase 1, 72 cases | Recompute function-set comparisons, primary agreement, inter-reviewer agreement, evidence-sufficiency comparisons, and persistence associations from the released coded responses and frozen outputs. Inspect all 720 original function-category judgments and verify their Supported-only sets. | The valid locked responses are the reference. The workbooks and their identifying metadata remain private. Public users can inspect the extracted coding but cannot independently authenticate it against omitted originals. |
| Post-hoc selection and gate diagnostics | Compare the selected profile with the full eligible set, inspect omission counts and joint conditions, and recompute matched downstream gate checks from fixed inputs. | This is a reporting-policy analysis after validation, not a new validation sample or a causal intervention on the complete evidence pipeline. Removing shared gates does not regenerate function gates. |
| Uncertainty and sensitivity | Recompute documented paired-case intervals, fixed-stratum sensitivity, strict versus permissive sufficiency, and reportable-only persistence analyses from the coded cases. Preserve the documented seed and case order when checking original simulation results. | Intervals describe these selected cases. Resampling does not repair reviewer dependence, unknown pilot overlap, sparse strata, or unavailable upstream evidence. |
| Proxy analyses | Reconstruct the documented binary outcomes from included count fields and refit implemented feature comparisons using the archived developer-level folds. | The counts and scores are already constructed. Source-event extraction, identity linkage, and upstream feature construction are not repeated within folds. These are within-frame diagnostics; proxy outcomes are not an independent gold standard for governance function. |
| Phase 2 revealed-output review | Recompute 103 secondary point estimates from the 72 released coded rows using `src/reproduce_summaries.py`, including support, corrected-set agreement, containment, and stability. | Reviewers had seen the outputs; Phase 2 must not supply or revise Phase 1 reference labels. Historical confidence intervals are retained as explicitly labeled references, not recomputed by the summary script. Figure 7 still plots the historical aggregate snapshot. |
| Tables and figures | Replot Figures 3-7 and the supplementary proxy/sensitivity figures from the plotting package's historical aggregate tables and, for Figure 6, unlinked grouped persistence values. The summary script separately checks the core numerical tables for Figures 3-6. | This plotting route does not automatically consume newly rerun analysis outputs. Replotting a historical aggregate is different from recomputing it from participant-level data. Conceptual Figures 1 and 2 are outside the plotting reproduction. |
| Original holdout sampling and prior-case exclusion | Inspect the retained sampling protocol and author-side verification summaries. | Original canonical identifiers were part of SHA-256 ranking and exclusion matching. Replacement identifiers cannot reproduce the original sampling ranking or independently repeat the original exclusion check. Do not resample with the pseudonyms and call it the original holdout. |
| Platform sources to identity, events, 43 variables, and dimension scores | Inspect the documented conceptual map and frozen fields. | Complete executable source acquisition, identity links, unified events, indicator transformations, within-dimension weights, normalization cohorts and tie rules, and H-component construction are not available in this package. This upstream chain is not reproduced. |
| Research administration and independence | Read the documented timeline and limitations. | File locks and computation do not determine ethics status, reviewer consent, reviewer roles in construct development, data redistribution rights, or the effectiveness of disclosure protection. These require author records and decisions. |

## Coding and interpretation rules

- Phase 1 B-F reference sets contain only explicit **Supported** judgments. The long-form table `data/phase1_function_judgments.csv` preserves **Supported**, **Not supported**, **Unclear**, and **Unable to judge** as separate categories for all 72 cases, two reviewers, and five functions. These 720 judgments reproduce the released `A_set`/`B_set` fields. Both system-selected labels outside Reviewer B's support set are **Unclear**, not **Not supported**.
- All 72 evaluation cases remain in the principal case-level comparisons. Nonempty-output containment uses its stated subset, and label metrics use their stated label denominators. Two empty function sets do not establish agreement on why interpretation stopped.
- Phase 2 output-revealed judgments and the invalidated Phase 1 submission must not enter blinded comparisons. The package does not require a new review or change the locked judgments.
- Matched gate comparisons retain archived scores and function gates. Necessary-count comparators have a different interpretation and must not be described as independent reconstruction of semantic evidence.
- The three proxy outcomes use count-field rules documented in the manuscript: any of the six operational proxy counts greater than zero; reviewer-action count greater than zero; and OSS core-milestone count greater than zero. Platform reviewer actions concern developers, not the two study reviewers.
- Identity-reliability field H5 can support a stored-field subset check. It cannot by itself establish identity precision or rule out false merges and splits.

The bootstrap uses 20,000 paired-case resamples and seed 20260913, with separate random-number streams for the documented analyses. Replacement case labels preserve the analytical case sequence used by those calculations. The fixed proxy folds are carried over as assignments, not recomputed from replacement identifiers. Preserving order and cross-file joins is part of exact numerical comparability and must also be considered in the disclosure review.

## Observed local verification

The local reports inspected on 15 September 2026 establish the following for the recorded shared inputs:

- `outputs/summaries/SUMMARY_VERIFICATION.json` records successful recomputation of all 13,501 frozen developer decisions and comparison of the 23 derived output fields. Numeric checks use absolute tolerance 1e-15; nine serialization differences at floating-point precision are documented. Stored reference values are retained for downstream regression after this comparison.
- The same report verifies 46 historical Phase 1 point estimates and 103 Phase 2 secondary point estimates within absolute tolerance 1e-12, all 720 detailed Phase 1 function judgments, and the core figure tables. Rank correlations use the stated 4,345-developer denominator.
- The selection, metric, and reviewer-diagnostic reports in `outputs/diagnostics/` record byte-identical regression for eight selection CSVs, six metric CSVs, and six diagnostic CSVs, respectively. The metric analysis includes the documented new post-hoc bootstrap intervals.
- `outputs/figures/plot_verification.json` records eight plotting-input checks, seven PDF/PNG figure pairs, and six table round trips. The plotting preparation record reports that all seven PNGs match the manuscript previews byte for byte in its tested environment. This identity need not hold across different fonts or rendering-library versions.

The summary script does not regenerate the historical confidence intervals attached to its 149 point estimates. It retains them in fields explicitly named `historical_ci_low_not_recomputed` and `historical_ci_high_not_recomputed`. These references are distinct from the post-hoc intervals actually recomputed by the metric script.

These checks are numerical and file-based evidence. The completed package inventory and isolated-directory entry-point run have their own acceptance checks in the release checklist; local analysis reports alone do not settle those checks or the author disclosure decisions.

## Remaining case-separation and reviewer-role boundaries

The archived selection summary records 853 available prior-case exclusion identifiers and zero overlap between that available set and the 72 selected developers. The exclusion set includes all candidate matches for ambiguous prior records; 853 is not the count of confirmed development cases.

Canonical identifiers for 26 early instrument-development pilot cases were unavailable in the retained selection record. This is an unverified exclusion boundary, not a finding that 26 cases overlap. It is distinct from the 23 cases assigned A in Study 1's diagnostic subset. Any later recovery of the pilot mapping should be reported as a dated retrospective check, with its actual matched and unresolved counts.

The protocol called for any pilot-overlap replacement to occur before review, using the next SHA-256-ranked candidate in the same stratum and a recorded log. The shared package must not replace cases or judgments retrospectively to assert that this step occurred. If an actual overlap is established, the authors must report what happened and its consequence for the holdout claim.

Separate completion of differently ordered blinded materials does not establish that Reviewer A or Reviewer B was independent of construct development. Their development roles remain an author-confirmation item. The structured review summaries were generated from the same frozen aggregates and proxy counts, so evidence construction also remains a distinct dependency. The appropriate description is a separately sampled, blinded re-evaluation with the documented limitations.

## Disclosure and access

High-dimensional counts, scores, gate patterns, activity histories, and cross-file joins can act as indirect identifiers when compared with public platform information. Removing names, original identifiers, and raw text does not prove that such matching is impossible. The authors must assess the combinations actually released, including file metadata, examples, row order, plots, and any existing public copies of related materials.

If the disclosure review requires coarsening or removing numerical fields, the scope of exact recomputation must be reassessed and the transformed inputs must be verified again. A restricted review package may preserve exact computations while limiting access. The scope statement, access instructions, and manuscript availability statement should agree with the route actually provided.

The included software is supplied under the Apache License 2.0 in `LICENSE`; this does not assign the same terms to the data or third-party material. Code ownership, third-party terms, derived-data redistribution permissions, expert-review consent, and any institutional ethics determination remain subject to author confirmation. The companion [release checklist](RELEASE_CHECKLIST.md) records the outstanding decisions without treating peer-review availability as unrestricted-publication approval.

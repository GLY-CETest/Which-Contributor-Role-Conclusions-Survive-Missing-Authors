# Release checklist

## Current status

This pseudonymized package has been supplied through the anonymous peer-review route at <https://anonymous.4open.science/r/ebce-reproducibility-materials-B452/>. This record does not establish a persistent archival deposit, independent access test, ethics approval, consent record, data-license grant, unrestricted-publication approval, or completion of the pending disclosure assessment. The included software has an Apache License 2.0 file; the outstanding rights and data-permission checks below remain separate. An unchecked item remains pending and must not be presented as a completed historical step.

Anonymous peer-review availability and unrestricted redistribution are separate states. The remaining author decisions below therefore continue to apply to any later archival or unrestricted release.

## Access route and manuscript alignment

- [x] **Anonymous review route selected:** the pseudonymized package was supplied through the anonymous peer-review URL recorded above; this does not constitute an unrestricted archival release.
- [ ] **Independent access test pending:** confirm that the reviewer-facing URL opens without author credentials and exposes the intended version and files. Record any access instructions or procedure for access problems; no DOI or persistent identifier is claimed.
- [x] **Manuscript statement aligned:** the Data and code availability statement identifies the anonymous review route and limits the claim to the shared downstream materials.
- [ ] **Author check pending:** inspect repository ownership, visible author metadata, commit history, filenames, document properties, and links if the submission requires author anonymity.
- [ ] **Author decision pending:** define the scope and conditions of any access to original workbooks, source records, or identity mappings retained under author control. Do not put those materials into the shared package merely to claim complete reproducibility.

## Rights, consent, and research records

- [ ] **Author confirmation pending:** establish ownership and redistribution permission for the included source code and identify any third-party code and notices that must be preserved.
- [x] **Software license supplied:** the repository includes the Apache License 2.0 for its software; this does not license included data or third-party material.
- [ ] **Author confirmation pending:** determine whether the frozen developer fields, derived proxy counts, coded expert judgments, and other included data may be redistributed under the proposed conditions. Public visibility of source activity is not a recorded permission for this package.
- [ ] **Author decision pending:** document data terms separately from software terms where necessary. Do not assign a license to third-party material without authority.
- [ ] **Author confirmation pending:** document the applicable institutional ethics determination and reference, if any, and the basis of the statement in the manuscript. Do not create a retrospective approval claim.
- [ ] **Author confirmation pending:** verify the reviewers' consent for the proposed disclosure of their coded responses and any related metadata. Keep names, signatures, contact information, and free-text review notes outside the package unless separately justified and authorized.
- [ ] **Author confirmation pending:** document Reviewer A/B participation, if any, in construct development, threshold or rule design, case selection, and preparation of review materials. Separate this question from completion of the blind-review protocol.
- [ ] **Author confirmation pending:** resolve the 26-case early pilot exclusion where records permit, or retain the explicit unverified boundary. The 23-case A-assigned Study 1 subset is a different group definition. Do not assert zero overlap with the unavailable pilot list.
- [ ] **Author confirmation pending:** complete the manuscript's actual AI-use disclosure from the tools and uses that occurred. Package preparation does not establish the accuracy of any historical disclosure.

## Disclosure review of the package

- [ ] **Inspection pending:** confirm that original canonical IDs, usernames, email addresses, platform account IDs, organizations, project/object URLs, reviewer identities, signatures, credentials, and machine-specific paths are absent from distributed data, code, documentation, outputs, and metadata unless explicitly approved for release.
- [x] **Local file inspection completed:** no original-to-pseudonym lookup, reversible transformation key, reviewer workbook, free-text review notes, invalidated return, raw event excerpt, or author-only archive is included. The transformation map stays in the separate private author audit.
- [x] **Local transformation and join check completed:** developer tokens were randomly assigned, case tokens preserve only analytical sequence, and joins are consistent. Source-ID hashes and original case codes were excluded. Preserved order and numerical fingerprints remain part of the pending disclosure assessment.
- [ ] **Author assessment pending:** review indirect identification risk from exact counts, rare score/gate combinations, activity patterns, row order, cross-file joins, worked examples, and possible matching against public traces or other released packages. Record the outcome; do not label pseudonymized data completely anonymous on the strength of ID removal alone.
- [ ] **Author decision pending:** if risk requires coarsening, removing fields, or restricted access, document the changes and their effect on exact reproducibility. Repeat numerical and output checks after a transformation that affects analytical values.
- [x] **Limited file and metadata scan completed:** see `verification/PRIVACY_SCAN.json` and `verification/README.md`. No scanned direct identifier, private path, credential pattern, nonempty PDF author, or prohibited source container was found. This limited scan does not certify privacy or cover numerical re-identification.

## Computational handoff

These are acceptance checks for the shared package. Mark them complete only after inspecting the corresponding execution report or evidence for this version.

- [x] **Versioned inventory prepared:** `RELEASE_MANIFEST.json` records SHA-256 and size for distributed versioned files; `verify_release.py` checks it. Generated outputs are explicitly excluded and have their own run reports. Original-source and transformed-candidate hashes are distinguished.
- [x] **Author-side provenance check completed:** `docs/PROVENANCE.md` records the designated archive, original hash checks, retained/removed fields and unchanged source files. Original identifiers and the private extraction audit are outside this package.
- [x] **Local check completed, 15 September 2026:** the shared tables contained 13,501 unique developer pseudonyms; the holdout mapped 72 distinct cases to 72 distinct developers with no missing developer join. Phase 1 and Phase 2 each contained those same 72 case IDs. All 13,035 fixed-fold rows across three targets joined to the developer table. Repeat this check if these inputs change.
- [x] **Build evidence documented and package coding checked:** `specification/phase1_derivation_record.json` records the author-side comparison of valid locked workbooks with the extracted sets, sufficiency, primary, and persistence fields. `outputs/summaries/SUMMARY_VERIFICATION.json` verifies all 720 released function judgments against the Supported-only case sets. Authentication against the original workbooks remains an author-side check because they are withheld.
- [x] **Local computation checked:** Phase 1 functions consume valid coded Phase 1 inputs; Phase 2 is computed in a separate secondary branch. The invalidated return is absent from those inputs. The summary report records the separation and successful Phase 1 point-estimate checks.
- [x] **Isolated-directory run passed:** `verification/ISOLATED_RUN.json` records `python -B run_all.py --with-figures` on a fresh copy outside the project, without the private archive or prior outputs. The documented installed environment was reused; this is not a fresh-install or independent-machine test.
- [x] **Local regression passed:** the summary report checks 13,501 decisions and 23 derived fields, using numeric tolerance 1e-15 with nine documented serialization differences. All 46 Phase 1 and 103 Phase 2 secondary point estimates match historical references within 1e-12. The three diagnostic reports record byte-identical outputs for 20 CSVs: eight selection, six metric, and six reviewer-diagnostic tables.
- [x] **Local resampling checked:** the metric report records seed 20260913, 20,000 replicates, 72 paired cases, 27 strata, and the reportable subset of 39. The source preserves separate random-number streams and the mapped case sequence; all six metric CSVs reproduce the references. Historical intervals in the summary outputs are explicitly labeled as not recomputed.
- [x] **Implemented proxy refits checked:** the reviewer-diagnostic script reconstructs the documented binary outcomes and reuses retained folds; all 18 feature-comparison rows reproduce the reference CSV. The plotting documentation separately identifies the historical supplementary proxy curves as aggregate redraws, not those refits.
- [x] **Plotting scope and numerical rendering checks documented:** seven PDF/PNG pairs were generated; eight input snapshots and six table round trips passed. The plotting preparation record reports seven PNGs identical to the manuscript previews in the tested environment. Figures 3-7 and S1/S2 are historical-snapshot redraws; conceptual Figures 1 and 2 are not included in this plotting reproduction. Repeat visual checks if the rendering environment or plotting inputs change.
- [x] **Human-review scope documented:** Study 1 original human coding is not supplied and its diagnosis remains historical aggregate evidence. Phase 2 has 72 coded rows and 103 recomputed secondary point estimates; its historical intervals are reference-only. All 720 Phase 1 function judgments remain available with their original four categories.
- [x] **Sampling boundary documented:** shared scripts use the retained holdout membership and fixed folds; they do not recreate the original SHA-256 sample from replacement identifiers. The original sampling/exclusion checks remain author-archive evidence.
- [x] **Scope claims checked:** package documentation limits reproduction to frozen-input decisions and specified diagnostics. It does not claim reconstructed upstream identities/events/43 variables, independent identity accuracy, a new independent reviewer study, or population accuracy.

## Record any later archival disposition

For any later archival or unrestricted release, record the responsible author, date, access route, version/hash, rights and disclosure decision, and any unresolved limitation that users must see. A final public URL, DOI, or other persistent version identifier should be recorded only after it exists and has been tested.

This checklist does not change the manuscript, authorize an upload, or certify regulatory or publication compliance. It records the decisions and checks needed to keep the delivered access and the [reproducibility scope](REPRODUCIBILITY_SCOPE.md) accurate.

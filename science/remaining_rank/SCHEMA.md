# Remaining R rank portable certificate schema v1

CLI producer: `produce.py --package-root ROOT --out OUT`.
CLI independent checker: `verify.py --package-root ROOT --cert-dir OUT --out CHECK_OUT`.
Package root is the directory containing EXPECTED_SCIENTIFIC_INPUTS.json and science/inputs/graphs. Output directories must not exist and must be outside the input package. All paths in certificates are package-relative; no workspace path is required. Only Python standard library.

Input pin manifest SHA256 is fixed to `795d686373c1fe5738ad6261542d71722234ee122ecd493192dddd85ee45135b`. Both programs validate all 103 pinned input files, then use 100 pinned graph JSONs. Graph order is lexicographic input_path. Never read observed_run or reference ranking results as an oracle.

## CERTIFICATE.json

Top-level fields:
- schema_version: 1
- model: "R"
- target: {A: 5, B: 63, contribution: "H_all6-H_DEV_MER"}
- input_manifest_sha256: fixed hash above
- input_count: 103
- producer_sha256: SHA256 of produce.py (checker validates it against package file)
- graphs: list of records below.

Graph record fields:
- input_path: package-relative raw graph path.
- input_sha256, input_bytes, accounts, missing.
- anchor_histogram: object mapping decimal role mask strings to positive integer counts. Bits DEV=1 REP=2 MER=4 REV=8 COM=16 CHE=32. Missing keys mean zero. Masks sorted numerically when writing (dictionary order irrelevant).
- anchor_F: histogram[63]-histogram[5].
- resource_pools: object with keys DEV,REP,MER,REV,COM; each value is sorted missing-object indices. COM here means Comment resource, not assured COM role.
- departures: list sorted by account. Each {account: int, objects: [sorted alone-positive missing indices]}. Include all anchor DEV-MER accounts, including empty objects lists.
- all6_necessary: list sorted by account. Each {account: int, anchor_mask: int, demand: [sorted resource-name strings]}. CHE in anchor, not all6; all absent direct-role pools exist; if COM absent, at least one missing Comment has a not-known-own parent. Demand consists of absent direct roles plus COM when COM absent.
- subset_bounds: exactly 31 records in order: nonempty combinations of (DEV,REP,MER,REV,COM), by combination length then tuple order. Each {types: [names sorted lexicographically], resource_count: int, charged_count: int, free_count: int, gain_upper: int}. Charge departure if its nonempty object list is subset of selected resources; charge all6 if demand intersects selected types. Bound=free+min(charged,resource_count).
- selected_bound_index: index of first minimum gain_upper row.
- selected_resource_objects, selected_charged_accounts, selected_free_accounts: sorted integer lists. The account classes are disjoint.
- singleton_edges: sorted [object,account] pairs, every exactly positive singleton at anchor, all gains one. No duplicates.
- matching: sorted [object,account] pairs.
- vertex_cover: {objects: sorted int list, accounts: sorted int list}. Covers every singleton edge, cardinality equals matching cardinality.
- complete_assignment: sorted [missing_object_index, author_index_or_null] pairs; null means external; includes every missing object exactly once. Nonnull entries equal matching.
- attained_histogram: same format as anchor, by full R replay of complete assignment.
- attained_F, internal_assignments: integers.

## SUMMARY.json

schema_version=1; model="R"; status="passed"; target={A:5,B:63}; graphs=100; pinned_inputs_checked=103; accounts; missing; anchor_DEV_MER; anchor_all6; anchor_F; departure_candidates; all6_necessary_candidates; singleton_edges; matching_gain; selected_free_allowance; selected_effective_charged_allowance; positive_gain_upper; attained_DEV_MER; attained_all6; attained_F; full_domain_F_upper; maximum_bracket={lower_attained,upper_safe}; sharpness_claimed=false; exact_attainable_interval_claimed=false; minimum_budget_claimed=false; current_status="strict_order_certified" if full_domain_F_upper<0, otherwise "unresolved"; certificate_sha256; producer_sha256; input_manifest_sha256.

Checker must derive all substantive summary fields rather than trusting them, bind certificate hash, and reject tampered candidates, resources, bounds, matching, cover, assignments, roles or input. Its own output VERIFICATION.json should include status="passed", recomputed SUMMARY fields and checks count/identity; malformed/tampered inputs cause nonzero exit and no successful output directory.

Safe endpoint interpretation: attained singleton lower bounds the unknown full maximum; subset-resource capacity upper bounds it. With this fixed corpus expected regression values are [-54,-45], but programs compute them from raw data, not from old reports. No full-domain sharpness claim.

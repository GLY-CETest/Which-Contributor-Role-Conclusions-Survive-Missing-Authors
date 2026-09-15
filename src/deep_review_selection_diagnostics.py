"""Descriptive post-validation selection diagnostics fixed on 2026-09-13.

Frozen scores, semantic gates, rules and locked Phase 1 judgments are read-only.
The alternative outputs are diagnostics, never replacements for the validated
outputs. Only aggregates and three de-identified numerical examples are saved.
Package-local pseudonymized inputs are checked against their release manifest.
Original workbook-to-vector verification was performed during package assembly;
this public run checks coded vectors, not the withheld workbooks.
No inference or bootstrap is run.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import platform
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

from complete_archive_inputs import CompleteArchive, prior_tables, verify_tables_unchanged


ROOT = Path(__file__).resolve().parents[1]
OLD_COMPARATOR = ROOT / "expected/figures/architecture_ablation_holdout.csv"
DIMENSIONS = "BCDEF"
STAGES = ("general", "CONF", "frozen_function_gate", "score_floor_0.30", "near_max_window_0.07")
VARIANTS = (
    "original_selected_S",
    "all_eligible_E",
    "remove_general_and_CONF_keep_frozen_function_gates",
    "remove_CONF_only_keep_general_and_frozen_function_gates",
    "count_rule_comparator_without_shared_gates",
)
RULES = {
    "diagnostic_specification_date": "2026-09-13",
    "status": "post-validation descriptive diagnostic; not preregistered validation",
    "attribution_order": list(STAGES),
    "joint_omission_flag_semantics": {
        "population": "Each reviewer-supported label absent from original selected S, counted once per reviewer.",
        "general_failed": "Frozen general qualification flag is false, including its attribution/count requirements.",
        "CONF_below_floor": "Raw stored CONF_recomputed_ebce_ft < 0.40; evaluated independently of general qualification, not the combined formal flag.",
        "frozen_function_gate_failed": "Archived dimension-specific function gate is false, regardless of shared qualification.",
        "score_below_floor": "Frozen dimension score < 0.30, regardless of other gates.",
        "window_excluded": "True/False only for a dimension in frozen eligible E; NA otherwise. Because this output contains omissions only, evaluated window flags are True.",
        "interpretation": "Raw gate/score flags can overlap, but later stages do not represent independent sequential opportunities. The selection window is defined only after eligibility. Patterns are descriptions, not causal attributions or newly regenerated evidence decisions.",
    },
    "score_floor": 0.30,
    "membership_width": 0.07,
    "original_float_tolerance": 1e-15,
    "count_comparator_float_tolerance": 1e-12,
    "primary_tie_order": list(DIMENSIONS),
    "high_H5_descriptive_subsets": ["H5 >= 0.90", "H5 == 1.00"],
    "example_selection": "First matching holdout row in frozen map order; population fallback; no reviewer judgment used to select examples.",
    "missing_data": "Required fields must be populated; no imputation or exclusions.",
    "uncertainty": "Exact descriptions of the retained data only; no inferential intervals, hypothesis tests, or bootstrap.",
}


def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def output_csv(path, rows):
    if not rows:
        raise ValueError("Refusing an empty output without a schema")
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def output_json(path, data):
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False, allow_nan=False) + "\n", encoding="utf-8")


def parse_set(value):
    tokens = {token.strip() for token in str(value).replace(",", ";").split(";") if token.strip()}
    if not tokens <= set(DIMENSIONS):
        raise ValueError("Functional set contains a token outside B-F")
    return tokens


def ordered(values):
    return ";".join(d for d in DIMENSIONS if d in values)


def num(row, field):
    value = row[field]
    if value == "":
        raise ValueError(f"Missing required numeric field: {field}")
    result = float(value)
    if not math.isfinite(result):
        raise ValueError(f"Non-finite numeric field: {field}")
    return result


def bot(row):
    return row["bot_flag"].strip().lower() in {"yes", "true", "1", "bot"}


def frozen_gate(row, dimension):
    return row[f"{dimension}_gate_frozen_ebce_ft"] == "1"


def primary(row, eligible):
    return max(eligible, key=lambda d: (num(row, f"{d}_score_v2"), -DIMENSIONS.index(d))) if eligible else ""


def select(row, eligible, tolerance=1e-15):
    if not eligible:
        return set()
    top = num(row, f"{primary(row, eligible)}_score_v2")
    return {d for d in eligible if top - num(row, f"{d}_score_v2") <= 0.07 + tolerance}


def count_gate(row, d):
    fields = {
        "B": ("B_direct_event_count", "B_distinct_issue_count", 3),
        "C": ("C_direct_event_count", "C_distinct_mr_count", 2),
        "D": ("D_direct_event_count", "D_distinct_object_count", 2),
        "E": ("E_direct_event_count", "E_distinct_object_count", 2),
        "F": ("F_direct_event_count", "F_distinct_bridge_count", 2),
    }
    events, objects, minimum = fields[d]
    return num(row, events) >= minimum and num(row, objects) >= 2 and (d != "F" or num(row, "project_count") >= 2)


def variants(row):
    selected = parse_set(row["functional_membership_dimensions_ebce_ft"])
    eligible = parse_set(row["eligible_function_dimensions_ebce_ft"])
    raw_eligible = {d for d in DIMENSIONS if frozen_gate(row, d) and num(row, f"{d}_score_v2") >= .30}
    unshared = set() if bot(row) else select(row, raw_eligible)
    conf_only = unshared if row["general_evidence_gate_ebce_ft"] == "1" else set()
    count_eligible = {d for d in DIMENSIONS if count_gate(row, d) and num(row, f"{d}_score_v2") >= .30}
    count_selected = set() if bot(row) else select(row, count_eligible, tolerance=1e-12)
    return dict(zip(VARIANTS, (selected, eligible, unshared, conf_only, count_selected)))


def first_failure(row, d):
    if row["general_evidence_gate_ebce_ft"] != "1":
        return "general"
    if row["formal_evidence_condition_gate_ebce_ft"] != "1":
        return "CONF"
    if not frozen_gate(row, d):
        return "frozen_function_gate"
    if num(row, f"{d}_score_v2") < .30:
        return "score_floor_0.30"
    if d not in parse_set(row["functional_membership_dimensions_ebce_ft"]):
        return "near_max_window_0.07"
    return "selected"


def ratio(numerator, denominator):
    return numerator / denominator if denominator else None


def metrics(rows, judgments, variant):
    n = len(rows)
    totals = Counter()
    jaccards = []
    for row, reference in zip(rows, judgments):
        predicted = row["_variants"][variant]
        totals["predicted_labels"] += len(predicted)
        totals["reviewer_labels"] += len(reference)
        totals["true_positive_labels"] += len(predicted & reference)
        totals["false_positive_labels"] += len(predicted - reference)
        totals["false_negative_labels"] += len(reference - predicted)
        totals["nonempty_outputs"] += bool(predicted)
        totals["exact_set_cases"] += predicted == reference
        totals["joint_empty_cases"] += not predicted and not reference
        totals["overlap_or_joint_empty_cases"] += bool(predicted & reference) or (not predicted and not reference)
        totals["unsupported_addition_cases"] += bool(predicted - reference)
        totals["omitted_function_cases"] += bool(reference - predicted)
        totals["contained_nonempty_output_cases"] += bool(predicted) and predicted <= reference
        jaccards.append(len(predicted & reference) / len(predicted | reference) if predicted | reference else 1.0)
    result = {field: totals[field] for field in (
        "predicted_labels", "reviewer_labels", "true_positive_labels", "false_positive_labels", "false_negative_labels",
        "nonempty_outputs", "exact_set_cases", "joint_empty_cases", "overlap_or_joint_empty_cases",
        "unsupported_addition_cases", "omitted_function_cases", "contained_nonempty_output_cases",
    )}
    result.update(
        micro_precision=ratio(totals["true_positive_labels"], totals["predicted_labels"]),
        micro_recall=ratio(totals["true_positive_labels"], totals["reviewer_labels"]),
        exact_set_rate=ratio(totals["exact_set_cases"], n),
        mean_jaccard=sum(jaccards) / n,
        containment_nonempty=ratio(totals["contained_nonempty_output_cases"], totals["nonempty_outputs"]),
    )
    return result


def stage_rows(rows, reviewer, reference_sets=None):
    counts = Counter()
    cases = {stage: set() for stage in STAGES + ("selected",)}
    for index, row in enumerate(rows):
        labels = reference_sets[index] if reference_sets is not None else set(DIMENSIONS)
        for d in labels:
            stage = first_failure(row, d)
            counts[(stage, d)] += 1
            cases[stage].add(index)
    missed = sum(counts[(stage, d)] for stage in STAGES for d in DIMENSIONS)
    denominator = sum(len(labels) for labels in reference_sets) if reference_sets is not None else len(rows) * 5
    return [
        {
            "reviewer": reviewer, "stage": stage, "dimension": d,
            "label_count": sum(counts[(stage, f)] for f in DIMENSIONS) if d == "ALL" else counts[(stage, d)],
            "cases_with_stage_any_dimension": len(cases[stage]) if d == "ALL" else "",
            "total_reference_labels": denominator,
            "total_unselected_reference_labels": missed,
            "denominator_definition": "reviewer-supported labels" if reference_sets is not None else "all five dimension opportunities per developer; no reviewer truth",
        }
        for stage in STAGES + ("selected",) for d in ("ALL", *DIMENSIONS)
    ]


def omission_flag_patterns(rows, reviewer, reference_sets):
    """Aggregate overlapping raw conditions; do not infer a window for ineligible labels."""
    counts = Counter()
    cases = {}
    for index, (row, reference) in enumerate(zip(rows, reference_sets)):
        eligible = row["_variants"][VARIANTS[1]]
        selected = row["_variants"][VARIANTS[0]]
        for dimension in reference - selected:
            flags = (
                row["general_evidence_gate_ebce_ft"] != "1",
                num(row, "CONF_recomputed_ebce_ft") < .40,
                not frozen_gate(row, dimension),
                num(row, f"{dimension}_score_v2") < .30,
                dimension not in selected if dimension in eligible else "NA",
                first_failure(row, dimension),
            )
            counts[flags] += 1
            cases.setdefault(flags, set()).add(index)
    result = []
    # All keys are stringified only for a deterministic order, not to recode flags.
    for flags in sorted(counts, key=lambda values: tuple(str(value) for value in values)):
        general, conf, function, floor, window, stage = flags
        result.append({
            "reviewer": reviewer,
            "general_failed": general,
            "CONF_below_floor": conf,
            "frozen_function_gate_failed": function,
            "score_below_floor": floor,
            "window_excluded": window,
            "first_failed_stage": stage,
            "omitted_label_count": counts[flags],
            "cases_with_pattern": len(cases[flags]),
            "total_reviewer_omitted_labels": sum(counts.values()),
        })
    return result


def gate_summary(rows, sample):
    return {
        "sample": sample, "n": len(rows), "automation_bots": sum(bot(r) for r in rows),
        "general_pass": sum(r["general_evidence_gate_ebce_ft"] == "1" for r in rows),
        "general_fail_humans": sum(not bot(r) and r["general_evidence_gate_ebce_ft"] != "1" for r in rows),
        "general_pass_CONF_fail": sum(r["general_evidence_gate_ebce_ft"] == "1" and r["formal_evidence_condition_gate_ebce_ft"] != "1" for r in rows),
        "formal_pass": sum(r["formal_evidence_condition_gate_ebce_ft"] == "1" for r in rows),
        "shared_fail_any_frozen_function_gate": sum(r["formal_evidence_condition_gate_ebce_ft"] != "1" and any(frozen_gate(r, d) for d in DIMENSIONS) for r in rows),
        "H5_ge_0.90": sum(num(r, "H5_identity_resolution_reliability") >= .90 for r in rows),
        "H5_eq_1.00": sum(num(r, "H5_identity_resolution_reliability") == 1 for r in rows),
    }


def make_examples(population, holdout):
    predicates = (
        ("EX1_eligible_outside_window", lambda r: bool(r["_variants"][VARIANTS[1]] - r["_variants"][VARIANTS[0]])),
        ("EX2_unclassified_reportable_persistence", lambda r: r["functional_profile_status_ebce_ft"] == "functionally unclassified" and r["persistence_reportability_status_ebce_ft"] == "reportable temporal persistence"),
        ("EX3_general_stop", lambda r: not bot(r) and r["general_evidence_gate_ebce_ft"] != "1"),
    )
    numeric_fields = ["total_events", "complete_events", "distinct_event_dates", "active_months", "presence_span_days", "project_count", "A_score_v2"]
    numeric_fields += [f"{d}_score_v2" for d in DIMENSIONS]
    numeric_fields += ["H1_evidence_coverage", "H2_cross_source_consistency", "H3_critical_gap_rate", "H4_contextual_fit", "H5_identity_resolution_reliability"]
    numeric_fields += [f"{d}_gate_frozen_ebce_ft" for d in DIMENSIONS]
    numeric_fields += ["B_direct_event_count", "B_distinct_issue_count", "C_direct_event_count", "C_distinct_mr_count", "D_direct_event_count", "D_distinct_object_count", "E_direct_event_count", "E_distinct_object_count", "F_direct_event_count", "F_distinct_bridge_count"]
    output_fields = ["CONF_recomputed_ebce_ft", "FunctionalGCS_ebce_ft", "AdjFunctionalGCS_ebce_ft", "general_evidence_gate_ebce_ft", "formal_evidence_condition_gate_ebce_ft", "eligible_function_dimensions_ebce_ft", "functional_membership_dimensions_ebce_ft", "primary_function_dimension_ebce_ft", "functional_profile_margin_ebce_ft", "functional_profile_status_ebce_ft", "PersistenceScore_ebce_ft", "temporal_evidence_gate_ebce_ft", "persistence_reportability_status_ebce_ft", "persistence_reportability_reason_ebce_ft", "PersistenceScore_reported_ebce_ft"]
    result = []
    for name, predicate in predicates:
        matches = [r for r in holdout if predicate(r)]
        sample = "72-case holdout"
        if not matches:
            matches = [r for r in population if predicate(r)]
            sample = "study-frame population"
        if not matches:
            raise ValueError(f"No frozen example for {name}")
        row = matches[0]
        item = {"example": name, "source_sample": sample, "bot_flag": int(bot(row))}
        item.update({field: num(row, field) for field in numeric_fields})
        item.update({field: row[field] for field in output_fields})
        eligible = row["_variants"][VARIANTS[1]]
        selected = row["_variants"][VARIANTS[0]]
        item["eligible_not_selected"] = ordered(eligible - selected)
        top = num(row, f"{primary(row, eligible)}_score_v2") if eligible else None
        item.update({f"{d}_distance_from_highest_eligible": top - num(row, f"{d}_score_v2") if d in eligible else "" for d in DIMENSIONS})
        result.append(item)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=ROOT / "outputs/diagnostics")
    args = parser.parse_args()
    out = args.output_dir.resolve()
    if any(out.is_relative_to((ROOT / name).resolve()) for name in ("data", "expected", "specification", "src", "tests")):
        raise ValueError("Released inputs, references and code are read-only; choose a separate output directory")
    previous_tables = prior_tables(out, "selection")
    archive = CompleteArchive()
    spec, substrate_by_id, population = archive.frozen_inputs()
    mapping = archive.csv("holdout_map")
    phase, lock, workbook_checks = archive.phase1_vectors()
    core = archive.core()
    regression_reference_hash = sha256(OLD_COMPARATOR)
    if len(population) != 13501 or len(mapping) != 72 or len(phase) != 72:
        raise ValueError("Unexpected frozen row count")
    by_id = {r["canonical_developer_id"]: r for r in population}
    judgments = {r["case_id"]: r for r in phase}
    if len(by_id) != len(population) or len({r["canonical_developer_id"] for r in mapping}) != 72 or len(judgments) != 72:
        raise ValueError("Duplicate join keys")
    if set(judgments) != {r["case_id"] for r in mapping}:
        raise ValueError("Locked reviewer and mapping case sets differ")
    holdout = [by_id[r["canonical_developer_id"]] for r in mapping]
    if any(bot(r) for r in holdout):
        raise ValueError("Unexpected automated actor in human holdout")
    exact_fields = ["general_evidence_gate_ebce_ft", "formal_evidence_condition_gate_ebce_ft", "eligible_function_dimensions_ebce_ft", "functional_membership_dimensions_ebce_ft", "primary_function_dimension_ebce_ft", "functional_profile_status_ebce_ft", "temporal_evidence_gate_ebce_ft", "persistence_reportability_status_ebce_ft", "persistence_reportability_reason_ebce_ft"]
    numeric_fields = ["CONF_recomputed_ebce_ft", "FunctionalGCS_ebce_ft", "AdjFunctionalGCS_ebce_ft", "PersistenceScore_ebce_ft"]
    for row in population:
        computed = core.compute_row(substrate_by_id[row["canonical_developer_id"]], spec)
        for field in exact_fields:
            if row[field] != computed[field]:
                raise ValueError(f"Frozen baseline mismatch in {field}; identifiers suppressed")
        for field in numeric_fields:
            if not math.isclose(num(row, field), float(computed[field]), rel_tol=1e-13, abs_tol=1e-15):
                raise ValueError(f"Frozen numeric mismatch in {field}; identifiers suppressed")
        row["_variants"] = variants(row)
        if row["_variants"][VARIANTS[0]] != select(row, row["_variants"][VARIANTS[1]]):
            raise ValueError("Independent selection did not reproduce frozen membership")
    for item, row in zip(mapping, holdout):
        if parse_set(judgments[item["case_id"]]["spec_set"]) != row["_variants"][VARIANTS[0]]:
            raise ValueError("Locked spec set and official output mismatch")
    comparisons, omissions, joint_patterns = [], [], []
    for reviewer in "AB":
        reference = [parse_set(judgments[item["case_id"]][f"{reviewer}_set"]) for item in mapping]
        for variant in VARIANTS:
            comparisons.append({"sample": "72-case holdout", "reviewer": reviewer, "variant": variant, "n": 72, **metrics(holdout, reference, variant)})
        omissions.extend(stage_rows(holdout, reviewer, reference))
        joint_patterns.extend(omission_flag_patterns(holdout, reviewer, reference))
    baseline = {row["reviewer"]: row for row in comparisons if row["variant"] == VARIANTS[0]}
    for reviewer, expected in {"A": (63, 63, 0, 70), "B": (63, 61, 2, 50)}.items():
        observed = tuple(baseline[reviewer][key] for key in ("predicted_labels", "true_positive_labels", "false_positive_labels", "false_negative_labels"))
        if observed != expected:
            raise ValueError(f"Locked baseline regression failed for reviewer {reviewer}")
        attributed = sum(r["label_count"] for r in omissions if r["reviewer"] == reviewer and r["dimension"] == "ALL" and r["stage"] in STAGES)
        if attributed != expected[-1]:
            raise ValueError("Omission attribution does not sum to baseline false negatives")
        reviewer_patterns = [r for r in joint_patterns if r["reviewer"] == reviewer]
        if sum(r["omitted_label_count"] for r in reviewer_patterns) != expected[-1]:
            raise ValueError("Joint omission patterns do not sum to baseline false negatives")
        for stage in STAGES:
            joint_count = sum(r["omitted_label_count"] for r in reviewer_patterns if r["first_failed_stage"] == stage)
            sequential_count = next(r["label_count"] for r in omissions if r["reviewer"] == reviewer and r["dimension"] == "ALL" and r["stage"] == stage)
            if joint_count != sequential_count:
                raise ValueError("Joint flag patterns disagree with unchanged first-failure attribution")
    previous = [r for r in read_csv(OLD_COMPARATOR) if r["architecture"] == "Revised B-F without general/CONF gates"]
    for old in previous:
        current = next(r for r in comparisons if r["variant"] == VARIANTS[-1] and r["reviewer"] == old["reviewer"])
        for current_key, old_key in (("nonempty_outputs", "functional_coverage"), ("unsupported_addition_cases", "unsupported_addition_cases"), ("exact_set_cases", "exact_set_n")):
            if current[current_key] != int(old[old_key]):
                raise ValueError("Historical count-rule comparator regression failed")
        for key in ("micro_precision", "micro_recall", "mean_jaccard"):
            if not math.isclose(current[key], float(old[key]), abs_tol=1e-14):
                raise ValueError("Historical count-rule comparator metric mismatch")
    coverage, opportunities, differences = [], [], []
    samples = (("study-frame population", population), ("72-case holdout", holdout))
    for sample, rows in samples:
        for variant in VARIANTS:
            sets = [r["_variants"][variant] for r in rows]
            coverage.append({"sample": sample, "variant": variant, "n": len(rows), "nonempty_outputs": sum(bool(s) for s in sets), "single_outputs": sum(len(s) == 1 for s in sets), "mixed_outputs": sum(len(s) > 1 for s in sets), "empty_outputs": sum(not s for s in sets), "reported_labels": sum(len(s) for s in sets), "changed_sets_vs_original": sum(s != r["_variants"][VARIANTS[0]] for s, r in zip(sets, rows)), "labels_added_vs_original": sum(len(s - r["_variants"][VARIANTS[0]]) for s, r in zip(sets, rows)), "labels_removed_vs_original": sum(len(r["_variants"][VARIANTS[0]] - s) for s, r in zip(sets, rows))})
        opportunities.extend({"sample": sample, **record} for record in stage_rows(rows, "not_applicable"))
        for d in DIMENSIONS:
            differences.append({"sample": sample, "dimension": d, "count_rule_true_frozen_gate_false": sum(count_gate(r, d) and not frozen_gate(r, d) for r in rows), "frozen_gate_true_count_rule_false": sum(frozen_gate(r, d) and not count_gate(r, d) for r in rows), "count_rule_true_frozen_gate_false_score_ge_0.30_human": sum(not bot(r) and count_gate(r, d) and not frozen_gate(r, d) and num(r, f"{d}_score_v2") >= .30 for r in rows)})
    gate_counts = [gate_summary(rows, sample) for sample, rows in samples]
    examples = make_examples(population, holdout)
    limitations = [
        "Comparisons are post-validation descriptions of purposively selected cases, not new independent validation or threshold tuning.",
        "E contains every qualified dimension meeting its frozen functional gate and score floor; S selects eligible dimensions near the largest score. The maximum is always selected, so the window cannot turn a nonempty E into an unclassified profile.",
        "Stage attribution uses first failure in a fixed order. Conditions may overlap; the partition is descriptive rather than a unique causal explanation of errors.",
        "Joint omission patterns separately retain raw general, CONF, archived function-gate and score-floor failures. CONF is evaluated from its numeric value, independent of general qualification. Window exclusion is NA outside eligible E, so unqualified labels are not treated as independent opportunities to fail the selection window.",
        "Reviewer-supported but unselected labels are disagreements with the corresponding reviewer, not established population ground-truth errors.",
        "Removing shared gates while retaining archived function gates isolates only downstream selection logic. Upstream semantic/completeness decisions cannot be reconstructed, and a fully independent upstream counterfactual is not claimed.",
        "The historical count-rule comparator replaces frozen semantic gates with aggregate necessary count conditions; it is not labeled a clean removal of the shared gates.",
        "No holdout case passes the general gate but fails CONF, so these cases cannot independently validate the CONF cutoff.",
        "H5 subset counts describe an internal reliability indicator, not independent identity-linkage accuracy.",
        "Three numerical examples reproduce frozen records after removing identifying fields. They illustrate arithmetic only and are not independently validated evidence chains. Frozen function gates remain inputs.",
        "Empty-empty Jaccard equals 1; containment is separately reported only among nonempty outputs. Precision/recall aggregate labels, while unsupported-addition cases count developers with at least one unsupported label.",
    ]
    results = {"rules": RULES, "release_provenance": archive.provenance(), "gate_summary": gate_counts, "coverage": coverage, "holdout_metrics": comparisons, "omission_attribution": omissions, "omission_flag_patterns": joint_patterns, "gate_definition_differences": differences, "examples": examples, "limitations": limitations}
    out.mkdir(parents=True, exist_ok=True)
    tables = {"selection_coverage.csv": coverage, "selection_holdout_metrics.csv": comparisons, "selection_omission_attribution.csv": omissions, "selection_omission_flag_patterns.csv": joint_patterns, "selection_dimension_opportunities.csv": opportunities, "selection_gate_summary.csv": gate_counts, "selection_gate_definition_differences.csv": differences, "selection_examples.csv": examples}
    for name, records in tables.items():
        output_csv(out / name, records)
    output_json(out / "selection_results.json", results)
    lines = ["# Selection and shared-gate diagnostics, 2026-09-13", "", "Post-validation descriptive analysis using package-local pseudonymized frozen inputs and coded Phase 1 vectors derived from the July 30 research archive. Original valid workbook returns were checked during package assembly; this release does not contain or independently recheck those workbooks. No specification or reviewer label is changed, and no inferential test or bootstrap is run. Expected aggregate CSVs serve only as regression references.", "", "## Holdout set correspondence", "", "| Output | Reviewer | Predicted labels | TP | FP | FN | Precision | Recall | Exact sets |", "|---|---|---:|---:|---:|---:|---:|---:|---:|"]
    for r in comparisons:
        lines.append(f"| {r['variant']} | {r['reviewer']} | {r['predicted_labels']} | {r['true_positive_labels']} | {r['false_positive_labels']} | {r['false_negative_labels']} | {r['micro_precision']:.3f} | {r['micro_recall']:.3f} | {r['exact_set_cases']}/72 |")
    lines += ["", "## Unselected reviewer-supported labels", "", "| First failed stage | Reviewer A | Reviewer B |", "|---|---:|---:|"]
    for stage in STAGES:
        values = [next(r["label_count"] for r in omissions if r["reviewer"] == reviewer and r["dimension"] == "ALL" and r["stage"] == stage) for reviewer in "AB"]
        lines.append(f"| {stage} | {values[0]} | {values[1]} |")
    lines += ["", "Joint flags are retained in selection_omission_flag_patterns.csv. They describe only original omissions: the raw general, CONF, function-gate and score-floor failures are evaluated separately, while window exclusion is evaluated only for eligible dimensions and otherwise recorded as NA. These later-stage opportunities are conditional, not an independent exposure for every label. Summing patterns by first_failed_stage reproduces the sequential table above.", "", "## Interpretation boundaries", ""] + [f"- {note}" for note in limitations]
    lines += ["", "All machine-readable outputs use the selection_ prefix. selection_examples.csv contains H1-H5, scores, gate flags and count inputs sufficient to reproduce downstream arithmetic. Semantic gate construction itself remains upstream and unavailable.", ""]
    (out / "selection_report.md").write_text("\n".join(lines), encoding="utf-8")
    archive.verify_unchanged()
    if regression_reference_hash != sha256(OLD_COMPARATOR):
        raise ValueError("A historical regression reference changed during diagnostics")
    migration_regression = verify_tables_unchanged(out, previous_tables)
    output_names = [*tables, "selection_results.json", "selection_report.md"]
    manifest = {"rules": RULES, "generated_utc": datetime.now(timezone.utc).isoformat(), "python_version": platform.python_version(), "script_sha256": sha256(Path(__file__)), "archive_input_helper_sha256": sha256(Path(__file__).with_name("complete_archive_inputs.py")), "release_provenance": archive.provenance(), "regression_references": {"previous_count_comparator": {"path": str(OLD_COMPARATOR.relative_to(ROOT)), "sha256": regression_reference_hash, "role": "historical aggregate regression only; never primary analytical input"}}, "provenance_migration_regression": migration_regression, "verification": {"all_frozen_inputs_unchanged": True, "all_used_files_match_release_input_manifest": True, "population_baseline_rows_reproduced": len(population), "holdout_unique_rows_joined": len(holdout), "released_phase1_vectors": workbook_checks, "locked_phase1_baseline_labels": {reviewer: {key: baseline[reviewer][key] for key in ("predicted_labels", "true_positive_labels", "false_positive_labels", "false_negative_labels")} for reviewer in "AB"}, "joint_patterns_reproduce_unchanged_first_failure_counts": True, "historical_count_comparator_reproduced": True, "identifier_columns_exported": False}, "outputs": {name: {"sha256": sha256(out / name), "bytes": (out / name).stat().st_size} for name in output_names}, "limitations": limitations}
    output_json(out / "selection_manifest.json", manifest)
    print(json.dumps({"output_directory": str(out.relative_to(ROOT)) if out.is_relative_to(ROOT) else out.name, "gate_summary": gate_counts, "holdout_metrics": comparisons, "omission_counts": [r for r in omissions if r["dimension"] == "ALL"], "verification": manifest["verification"]}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

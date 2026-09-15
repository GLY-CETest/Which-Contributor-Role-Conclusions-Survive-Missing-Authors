"""Export core and reviewer point estimates from released, verified coded inputs.

Original upstream event/identity/semantic-gate construction is outside this run.
Phase 2 is a revealed-output secondary diagnostic and is kept separate from
blinded Phase 1. Historical intervals are references, not newly regenerated CIs.
"""
from __future__ import annotations

import argparse
from collections import Counter
import csv
import hashlib
import json
import math
from pathlib import Path
from statistics import mean

import numpy as np

from complete_archive_inputs import CompleteArchive
from deep_review_metrics_diagnostics import rho_rows
from blinded_algorithms import function_set, wilson

ROOT = Path(__file__).resolve().parents[1]


def read_table(path):
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def write_table(path, rows):
    fields = list(dict.fromkeys(k for row in rows for k in row))
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fields)
        writer.writeheader()
        writer.writerows(rows)


def primary_code(value):
    value = value.strip()
    return value[0] if value and value[0] in "BCDEF" else value


def nominal_kappa(a, b):
    labels = sorted(set(a) | set(b))
    n = len(a)
    if n == 0:
        return float("nan")
    observed = sum(x == y for x, y in zip(a, b)) / n
    ca, cb = Counter(a), Counter(b)
    expected = sum(ca[label] / n * cb[label] / n for label in labels)
    return (observed - expected) / (1 - expected) if expected < 1 else 1.0


def weighted_kappa(a, b, order, quadratic=False):
    """Original ordinal disagreement weighting; out-of-order categories excluded."""
    index = {value: i for i, value in enumerate(order)}
    pairs = [(index[x], index[y]) for x, y in zip(a, b) if x in index and y in index]
    if not pairs:
        return float("nan"), 0
    k, n = len(order), len(pairs)
    observed = np.zeros((k, k))
    for i, j in pairs:
        observed[i, j] += 1
    expected = np.outer(observed.sum(1), observed.sum(0)) / n
    weights = np.array([[abs(i - j) / (k - 1) for j in range(k)] for i in range(k)])
    if quadratic:
        weights *= weights
    denominator = (weights * expected).sum()
    return float(1 - (weights * observed).sum() / denominator) if denominator else 1.0, n


def rho(a, b):
    return float(rho_rows(np.array([a], dtype=float), np.array([b], dtype=float))[0])


def jaccard(a, b):
    return len(a & b) / len(a | b) if a | b else 1.0


def metric(rows, component, label, estimate, n, count="", note=""):
    rows.append({"component": component, "metric": label, "estimate": estimate,
                 "n": n, "count": count, "note": note})


def proportion(rows, component, label, values, note=""):
    values = list(values)
    metric(rows, component, label, sum(values) / len(values), len(values), sum(values), note)


def verify_historical(points, historical, label):
    index = {(r["component"], r["metric"]): r for r in historical}
    for row in points:
        key = row["component"], row["metric"]
        if key not in index:
            raise ValueError(f"Missing {label} regression reference: {key}")
        old = index[key]
        if int(old["n"]) != row["n"] or not math.isclose(float(old["estimate"]), row["estimate"], rel_tol=0, abs_tol=1e-12):
            raise ValueError(f"{label} point-estimate regression differs: {key}")
        if old.get("count", "") and int(old["count"]) != row["count"]:
            raise ValueError(f"{label} numerator regression differs: {key}")
        row["historical_estimate"] = old["estimate"]
        row["historical_ci_low_not_recomputed"] = old["ci_low"]
        row["historical_ci_high_not_recomputed"] = old["ci_high"]
    return {"point_estimates_checked": len(points), "absolute_tolerance": 1e-12,
            "all_passed": True, "historical_intervals_recomputed": False}


def phase1_points(phase, specs):
    """Rebuild all 46 historical Phase 1 point estimates from coded judgments."""
    rows, n = [], len(phase)
    pairs = lambda field: ([r[f"A_{field}"] for r in phase], [r[f"B_{field}"] for r in phase])
    primary = [[primary_code(value) for value in values] for values in pairs("primary")]
    sets = [[function_set(value) for value in values] for values in pairs("set")]
    component = "Phase1 inter-rater"
    proportion(rows, component, "Primary exact agreement", (a == b for a, b in zip(*primary)))
    metric(rows, component, "Primary Cohen kappa", nominal_kappa(*primary), n)
    proportion(rows, component, "Exact B-F set agreement", (a == b for a, b in zip(*sets)))
    proportion(rows, component, "Any function/status overlap", (bool(a & b) or (not a and not b) for a, b in zip(*sets)),
               "Historical label; numerically nonempty function overlap OR both sets empty, not matching stopping reasons.")
    metric(rows, component, "Mean set Jaccard", mean(jaccard(a, b) for a, b in zip(*sets)), n)
    for field, label in (("type", "Interpretation type"), ("suff", "Evidence sufficiency"), ("persistence_support", "Persistence support")):
        a, b = pairs(field)
        proportion(rows, component, label + " exact agreement", (x == y for x, y in zip(a, b)))
        if field == "type":
            metric(rows, component, label + " Cohen kappa", nominal_kappa(a, b), n)
        else:
            order = (["Insufficient", "Partially sufficient", "Sufficient"] if field == "suff" else
                     ["Insufficient temporal evidence", "Not supported", "Partially supported", "Supported"])
            for quadratic, weighting in ((False, "linear"), (True, "quadratic")):
                value, used = weighted_kappa(a, b, order, quadratic)
                metric(rows, component, label + f" {weighting} weighted kappa", value, used)
    for field, label in (("persistence_rating", "Persistence rating Spearman"), ("confidence", "Reviewer confidence Spearman"), ("quality", "Evidence-quality rating Spearman")):
        metric(rows, component, label, rho(*pairs(field)), n)
    spec_sets = [function_set(specs[r["case_id"]]["functional_membership_dimensions_ebce_ft"]) for r in phase]
    persistence = [specs[r["case_id"]]["PersistenceScore_ebce_ft"] for r in phase]
    for reviewer in "AB":
        component = "Specification-expert " + reviewer
        expert_sets = [function_set(r[f"{reviewer}_set"]) for r in phase]
        expert_primary = [primary_code(r[f"{reviewer}_primary"]) for r in phase]
        proportion(rows, component, "Exact function-set match", (a == b for a, b in zip(spec_sets, expert_sets)))
        proportion(rows, component, "Primary membership coverage", (p in s if p in set("BCDEF") else (not s and p in {"No clear function", "Insufficient evidence"}) for p, s in zip(expert_primary, spec_sets)))
        proportion(rows, component, "Any function overlap", (bool(a & b) or (not a and not b) for a, b in zip(spec_sets, expert_sets)))
        proportion(rows, component, "Full expert-set containment", (e <= s for e, s in zip(expert_sets, spec_sets)), "Direction is expert set within system set; distinct from system-set containment.")
        for dimension in "BCDEF":
            tp = sum(dimension in a and dimension in b for a, b in zip(spec_sets, expert_sets))
            predicted = sum(dimension in s for s in spec_sets)
            reference = sum(dimension in s for s in expert_sets)
            metric(rows, component, dimension + " precision", tp / predicted, predicted, tp)
            metric(rows, component, dimension + " recall", tp / reference, reference, tp)
        metric(rows, "Persistence " + reviewer, "PersistenceScore-rating Spearman", rho(persistence, [r[f"{reviewer}_persistence_rating"] for r in phase]), n,
               note="All 72 raw scores, including unreportable scores; reportable-only diagnostic is separate.")
    return rows


def phase2_points(phase2, phase1):
    """Revealed-output support and corrected interpretations, kept secondary."""
    rows, n = [], len(phase2)
    accepted = {"Fully supported", "Partially supported"}
    order = ["Not supported", "Partially supported", "Fully supported"]
    for field, label in (("functional", "Functional output support"), ("persistence", "Persistence output support"), ("evidence", "Evidence-status support"), ("overall", "Overall interpretation support")):
        a = [r[f"A_Phase2_{field}_support"] for r in phase2]
        b = [r[f"B_Phase2_{field}_support"] for r in phase2]
        for reviewer, values in (("A", a), ("B", b)):
            for category in (*order[::-1], "Unable to judge"):
                proportion(rows, "Phase 2 reviewer " + reviewer, label + ": " + category, (value == category for value in values))
            proportion(rows, "Phase 2 reviewer " + reviewer, label + ": at least partially supported", (value in accepted for value in values))
        proportion(rows, "Phase 2 inter-rater", label + " exact agreement", (x == y for x, y in zip(a, b)))
        metric(rows, "Phase 2 inter-rater", label + " nominal Cohen kappa", nominal_kappa(a, b), n)
        for quadratic, weighting in ((False, "linear"), (True, "quadratic")):
            value, used = weighted_kappa(a, b, order, quadratic)
            metric(rows, "Phase 2 inter-rater", label + f" {weighting} weighted kappa", value, used,
                   note="Pairs including Unable to judge are excluded from ordinal kappa only.")
        proportion(rows, "Phase 2 joint support", "Both reviewers at least partially support " + label, (x in accepted and y in accepted for x, y in zip(a, b)), "Secondary revealed-output review, not independent blinded validity.")
    corrected = {reviewer: [function_set(r[f"{reviewer}_corrected_set"]) for r in phase2] for reviewer in "AB"}
    primary = {reviewer: [primary_code(r[f"{reviewer}_corrected_primary"]) for r in phase2] for reviewer in "AB"}
    component = "Phase 2 corrected interpretations"
    proportion(rows, component, "Exact corrected B-F set agreement", (a == b for a, b in zip(corrected["A"], corrected["B"])))
    proportion(rows, component, "Any corrected function/status overlap", (bool(a & b) or (not a and not b) for a, b in zip(corrected["A"], corrected["B"])))
    metric(rows, component, "Mean corrected-set Jaccard", mean(jaccard(a, b) for a, b in zip(corrected["A"], corrected["B"])), n)
    proportion(rows, component, "Corrected primary exact agreement", (a == b for a, b in zip(primary["A"], primary["B"])))
    metric(rows, component, "Corrected primary Cohen kappa", nominal_kappa(primary["A"], primary["B"]), n)
    spec_sets = [function_set(r["spec_set"]) for r in phase2]
    for reviewer in "AB":
        values = corrected[reviewer]
        proportion(rows, "Phase 2 reviewer " + reviewer, "Cases with at least one unclear/unable corrected function", (bool(function_set(r[f"{reviewer}_uncertain_functions"])) for r in phase2))
        component = "Phase 2 specification–expert " + reviewer
        proportion(rows, component, "Exact corrected-set match", (e == s for e, s in zip(values, spec_sets)))
        proportion(rows, component, "Corrected-primary membership coverage", (p in s if p in set("BCDEF") else (not s and p in {"No clear function", "Insufficient evidence"}) for p, s in zip(primary[reviewer], spec_sets)))
        proportion(rows, component, "Any corrected function overlap", (bool(e & s) or (not e and not s) for e, s in zip(values, spec_sets)))
        proportion(rows, component, "Full corrected expert-set containment in specification", (e <= s for e, s in zip(values, spec_sets)))
        proportion(rows, component, "Full specification-set containment in corrected expert set", (s <= e for e, s in zip(values, spec_sets)), "All 72 cases; empty system sets count as contained.")
        for dimension in "BCDEF":
            tp = sum(dimension in e and dimension in s for e, s in zip(values, spec_sets))
            predicted, reference = sum(dimension in s for s in spec_sets), sum(dimension in e for e in values)
            metric(rows, component, dimension + " precision vs corrected set", tp / predicted, predicted, tp)
            metric(rows, component, dimension + " recall vs corrected set", tp / reference, reference, tp)
        initial = [function_set(phase1[r["case_id"]][f"{reviewer}_set"]) for r in phase2]
        initial_primary = [primary_code(phase1[r["case_id"]][f"{reviewer}_primary"]) for r in phase2]
        component = "Phase 1→2 stability reviewer " + reviewer
        proportion(rows, component, "Exact function-set stability", (a == b for a, b in zip(initial, values)))
        metric(rows, component, "Mean function-set Jaccard", mean(jaccard(a, b) for a, b in zip(initial, values)), n)
        proportion(rows, component, "Primary interpretation stability", (a == b for a, b in zip(initial_primary, primary[reviewer])))
    return rows


def function_judgment_counts(phase, judgments):
    keys = {(r["case_id"], r["reviewer"], r["function"]): r["judgment"] for r in judgments}
    wanted = {(r["case_id"], reviewer, d) for r in phase for reviewer in "AB" for d in "BCDEF"}
    if len(judgments) != 720 or len(keys) != 720 or set(keys) != wanted:
        raise ValueError("Phase 1 detailed judgments do not cover each case-reviewer-function exactly once")
    categories = ("Supported", "Not supported", "Unclear", "Unable to judge")
    if set(keys.values()) - set(categories):
        raise ValueError("Unexpected Phase 1 function-judgment category")
    output = []
    for reviewer in "AB":
        for row in phase:
            supported = {d for d in "BCDEF" if keys[row["case_id"], reviewer, d] == "Supported"}
            if supported != function_set(row[f"{reviewer}_set"]):
                raise ValueError("Detailed Supported-only judgments differ from released case set")
        for dimension in "BCDEF":
            selected_cases = [r["case_id"] for r in phase if dimension in function_set(r["spec_set"])]
            for category in categories:
                output.append({"reviewer": reviewer, "function": dimension, "judgment": category,
                               "system_selected_label_count": sum(keys[case, reviewer, dimension] == category for case in selected_cases),
                               "system_selected_dimension_n": len(selected_cases)})
    for reviewer, supported in (("A", 63), ("B", 61)):
        if sum(r["system_selected_label_count"] for r in output if r["reviewer"] == reviewer and r["judgment"] == "Supported") != supported:
            raise ValueError("Detailed support counts fail locked baseline regression")
    if sum(r["system_selected_label_count"] for r in output if r["reviewer"] == "B" and r["judgment"] == "Unclear") != 2:
        raise ValueError("The two selected labels outside B's Supported-only set must remain Unclear")
    return output


def core_summaries(population):
    human = [r for r in population if r["functional_profile_status_ebce_ft"] != "automation/bot actor"]
    general = [r for r in population if r["general_evidence_gate_ebce_ft"] == "1"]
    formal = [r for r in population if r["formal_evidence_condition_gate_ebce_ft"] == "1"]
    status = Counter(r["functional_profile_status_ebce_ft"] for r in population)
    interpreted = status["single functional interpretation"] + status["mixed functional interpretation"]
    counts = (len(population), len(human), len(general), len(formal), interpreted,
              status["functionally unclassified"], status["insufficient evidence"], status["automation/bot actor"])
    ref = read_table(ROOT / "expected/figures/figure3_evidence_qualification.csv")
    if counts != tuple(int(r["count"]) for r in ref):
        raise ValueError("Qualification funnel differs from figure reference")
    funnel = [{"stage": r["stage"], "count": count, "share_of_attributed": count / len(population)} for r, count in zip(ref, counts)]
    a_primary = [r for r in population if r["primary_profile_dimension_v2_2"] == "A"]
    destinations = Counter(r["primary_function_dimension_ebce_ft"] or "UNCLASSIFIED" for r in a_primary)
    ref = read_table(ROOT / "expected/figures/figure4_a_primary_migration.csv")
    if len(a_primary) != 2038 or any(destinations[r["destination"]] != int(r["count"]) for r in ref):
        raise ValueError("Initial A-primary migration differs from figure reference")
    migration = [{"destination": r["destination"], "count": destinations[r["destination"]], "n_initial_A_primary": 2038,
                  "share_of_initial_A_primary": destinations[r["destination"]] / 2038} for r in ref]
    initial = Counter(r["profile_status_v2_2"] for r in formal)
    revised = Counter(r["functional_profile_status_ebce_ft"] for r in formal)
    initial_states = dict(single="single_profile", mixed="mixed_profile", unclassified="unclassified")
    revised_states = dict(single="single functional interpretation", mixed="mixed functional interpretation", unclassified="functionally unclassified")
    architecture = []
    for ref in read_table(ROOT / "expected/figures/figure5_architecture_comparison.csv"):
        initial_row = ref["architecture"] == "Initial A-F"
        count = (initial if initial_row else revised)[(initial_states if initial_row else revised_states)[ref["status"]]]
        if count != int(ref["count"]):
            raise ValueError("Architecture status differs from figure reference")
        architecture.append({"architecture": ref["architecture"], "status": ref["status"], "count": count,
                             "n_evidence_qualified": len(formal), "share_of_evidence_qualified": count / len(formal)})
    function_time = []
    for ref in read_table(ROOT / "expected/figures/figure6_function_time_summary.csv"):
        selected = [r for r in formal if (r["primary_function_dimension_ebce_ft"] or "UNCLASSIFIED") == ref["group"]]
        count = sum(r["persistence_reportability_status_ebce_ft"] == "reportable temporal persistence" for r in selected)
        if len(selected) != int(ref["n"]) or count != int(ref["persistence_reportable_n"]):
            raise ValueError("Function-time table differs from figure reference")
        low, high = wilson(count, len(selected))
        function_time.append({"primary_function_group": ref["group"], "n": len(selected), "persistence_reportable_n": count,
                              "persistence_reportable_rate": count / len(selected), "wilson_ci_low": low, "wilson_ci_high": high})
    correlations = []
    for initial_field, revised_field in (("CoreGCS_v2", "FunctionalGCS_ebce_ft"), ("AdjGCS_v2_2_final", "AdjFunctionalGCS_ebce_ft")):
        estimate = rho([r[initial_field] for r in formal], [r[revised_field] for r in formal])
        if round(estimate, 3) != .991 or len(formal) != 4345:
            raise ValueError("Core rank correlation or denominator differs from manuscript")
        correlations.append({"initial_field": initial_field, "revised_field": revised_field, "n": len(formal), "spearman_rho": estimate,
                             "rounded_manuscript_rho": .991, "rule": "Average ranks on stored frozen numeric fields; no re-rounding or rescaling before ranking."})
    return {"core_qualification_funnel.csv": funnel, "core_A_primary_migration.csv": migration,
            "core_architecture_status.csv": architecture, "core_function_time.csv": function_time,
            "core_rank_correlations.csv": correlations}


def main(output_dir=ROOT / "outputs/summaries"):
    out = Path(output_dir).resolve()
    if any(out.is_relative_to((ROOT / name).resolve()) for name in ("data", "expected", "specification", "src", "tests")):
        raise ValueError("Released inputs, references and code are read-only")
    archive = CompleteArchive()
    _, _, population = archive.frozen_inputs()
    phase, _, _ = archive.phase1_vectors()
    specs = {r["case_id"]: r for r in archive.csv("holdout_specification")}
    phase = sorted(phase, key=lambda r: r["case_id"])
    p1 = phase1_points(phase, specs)
    p1_check = verify_historical(p1, archive.csv("phase1_metrics"), "Phase 1")
    phase2 = sorted(archive.csv("phase2_cases"), key=lambda r: r["case_id"])
    if len(phase2) != 72 or {r["case_id"] for r in phase2} != set(specs):
        raise ValueError("Phase 2 case coverage differs from locked Phase 1")
    p2 = phase2_points(phase2, {r["case_id"]: r for r in phase})
    p2_check = verify_historical(p2, read_table(ROOT / "expected/historical/phase2_metrics.csv"), "Phase 2")
    label_counts = function_judgment_counts(phase, archive.csv("phase1_function_judgments"))
    outputs = core_summaries(population)
    outputs.update({"phase1_point_estimates.csv": p1, "phase2_secondary_point_estimates.csv": p2,
                    "phase1_label_judgment_counts.csv": label_counts})
    out.mkdir(parents=True, exist_ok=True)
    for name, rows in outputs.items():
        write_table(out / name, rows)
    archive.verify_unchanged()
    report = {"status": "PASS", "phase1": p1_check, "phase2_secondary": p2_check,
              "core_figure_tables_checked": [3, 4, 5, 6], "correlation_denominator": 4345,
              "phase1_detailed_judgments_checked": 720,
              "phase1_reviewer_B_selected_non_supported_labels": {"Unclear": 2, "Not supported": 0, "Unable to judge": 0},
              "source": archive.provenance(),
              "outputs": {name: {"rows": len(rows), "sha256": hashlib.sha256((out / name).read_bytes()).hexdigest()} for name, rows in outputs.items()},
              "boundaries": ["Frozen downstream decisions are verified; source identities, events, normalized scores and semantic gates are not reconstructed.",
                             "Phase 1 point estimates use locked coded judgments, without Phase 2 feedback.",
                             "Phase 2 estimates are revealed-output secondary diagnostics, not independent blinded validation.",
                             "Historical confidence intervals are explicitly labeled references and are not regenerated by this summary script.",
                             "Core rank correlations use stored numeric fields with average tie ranks; arithmetic re-evaluation before ranking can perturb ties beyond reported precision."]}
    (out / "SUMMARY_VERIFICATION.json").write_text(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print(json.dumps({"status": "PASS", "tables": len(outputs), "phase1_points": len(p1), "phase2_secondary_points": len(p2)}, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=ROOT / "outputs/summaries")
    main(parser.parse_args().output_dir)

"""Post-validation metric diagnostics on the original locked 72 cases.

Only writes metrics_* files in outputs/diagnostics. No frozen input,
original metric output, figure, specification, or manuscript is changed.
Run with Python -B to avoid bytecode files. Requires NumPy.
All analytical inputs are package-local pseudonymized derivatives of the July 30
archive. Coded Phase 1 vectors are hash-checked; raw workbooks are not distributed.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import platform
from collections import Counter
from pathlib import Path

import numpy as np

from complete_archive_inputs import (
    CompleteArchive, existing_validation_algorithms, prior_tables, verify_tables_unchanged,
)

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs" / "diagnostics"
SEED = 20260913
REPLICATES = 20000
DIMENSIONS = "BCDEF"
ORIGINAL = ROOT / "expected" / "figures" / "blinded_validation_reanalysis.csv"


def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_csv(name, rows):
    fields = list(dict.fromkeys(key for row in rows for key in row))
    with (OUT / name).open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def average_ranks_rows(values):
    """Average ranks within each row, including ties, starting at one."""
    values = np.asarray(values, dtype=float)
    order = np.argsort(values, axis=1, kind="stable")
    sorted_values = np.take_along_axis(values, order, axis=1)
    n = values.shape[1]
    positions = np.arange(n)[None, :]
    different = sorted_values[:, 1:] != sorted_values[:, :-1]
    start = np.concatenate([np.ones((len(values), 1), dtype=bool), different], axis=1)
    end = np.concatenate([different, np.ones((len(values), 1), dtype=bool)], axis=1)
    first = np.maximum.accumulate(np.where(start, positions, 0), axis=1)
    last = np.minimum.accumulate(np.where(end, positions, n - 1)[:, ::-1], axis=1)[:, ::-1]
    result = np.empty_like(values)
    np.put_along_axis(result, order, 1.0 + (first + last) / 2.0, axis=1)
    return result


def rho_rows(x, y):
    x = average_ranks_rows(x)
    y = average_ranks_rows(y)
    x -= x.mean(axis=1, keepdims=True)
    y -= y.mean(axis=1, keepdims=True)
    numerator = (x * y).sum(axis=1)
    denominator = np.sqrt((x * x).sum(axis=1) * (y * y).sum(axis=1))
    return np.divide(numerator, denominator, out=np.full(len(x), np.nan), where=denominator > 0)


def interval(values):
    good = np.asarray(values)[np.isfinite(values)]
    low, high = np.quantile(good, [0.025, 0.975], method="linear") if len(good) else (None, None)
    return {
        "ci_low": None if low is None else float(low),
        "ci_high": None if high is None else float(high),
        "bootstrap_valid": int(len(good)),
        "bootstrap_undefined": REPLICATES - int(len(good)),
    }


def rate_boot(numerator, denominator, indices):
    top = np.asarray(numerator, dtype=float)[indices].sum(axis=1)
    bottom = np.asarray(denominator, dtype=float)[indices].sum(axis=1)
    return np.divide(top, bottom, out=np.full(REPLICATES, np.nan), where=bottom > 0)


def rate_row(reviewer, metric, numerator, denominator, indices, scheme, notes=""):
    top, bottom = int(np.sum(numerator)), int(np.sum(denominator))
    return {
        "reviewer": reviewer, "metric": metric, "bootstrap_scheme": scheme,
        "n_cases": len(numerator), "numerator": top, "denominator": bottom,
        "estimate": top / bottom if bottom else None,
        **interval(rate_boot(numerator, denominator, indices)), "notes": notes,
    }


def draw_indices(rng, n, strata=None):
    if strata is None:
        return rng.integers(0, n, size=(REPLICATES, n))
    parts = []
    for name in sorted(set(strata)):
        members = np.flatnonzero(strata == name)
        parts.append(members[rng.integers(0, len(members), size=(REPLICATES, len(members)))])
    return np.concatenate(parts, axis=1)


def main(output_dir=OUT):
    global OUT
    OUT = Path(output_dir).resolve()
    if any(OUT.is_relative_to((ROOT / name).resolve()) for name in ("data", "expected", "specification", "src", "tests")):
        raise ValueError("Released inputs, references and code are read-only; choose a separate output directory")
    previous_tables = prior_tables(OUT, "metrics")
    archive = CompleteArchive()
    phase_rows, lock, locked_workbook_hashes = archive.phase1_vectors()
    spec_rows = archive.csv("holdout_specification")
    archive.json("holdout_protocol")
    algorithms, algorithm_dependency = existing_validation_algorithms(phase_rows, spec_rows)
    function_set = algorithms.function_set
    fisher_two_sided = algorithms.fisher_two_sided
    regression_reference_hash = sha256(ORIGINAL)
    phase = {row["case_id"]: row for row in phase_rows}
    spec = {row["case_id"]: row for row in spec_rows}
    assert len(phase_rows) == len(spec_rows) == len(phase) == len(spec) == 72
    assert set(phase) == set(spec)
    case_order = sorted(phase)
    rows = [phase[case] for case in case_order]
    specs = [spec[case] for case in case_order]
    strata = np.array([row["selection_stratum"] for row in rows])
    assert all(row["selection_stratum"] == s["_selection_stratum"] for row, s in zip(rows, specs))
    strata_counts = Counter(strata.tolist())
    assert len(strata_counts) == 27
    assert lock["phase1_case_count"] == 72 and lock["qa_status"] == "PASS"

    system_sets = [function_set(row["spec_set"]) for row in rows]
    assert all(system == function_set(s["functional_membership_dimensions_ebce_ft"])
               for system, s in zip(system_sets, specs))
    system = np.array([[d in value for d in DIMENSIONS] for value in system_sets])
    reviewers = {
        reviewer: np.array([[d in function_set(row[f"{reviewer}_set"]) for d in DIMENSIONS] for row in rows])
        for reviewer in ("A", "B")
    }
    persistence = np.array([float(row["PersistenceScore_ebce_ft"]) for row in specs])
    ratings = {reviewer: np.array([float(row[f"{reviewer}_persistence_rating"]) for row in rows])
               for reviewer in ("A", "B")}
    assert np.isfinite(persistence).all()
    assert all(np.isfinite(y).all() and np.isin(y, [1, 2, 3, 4, 5]).all() for y in ratings.values())
    reportable = np.array([s["persistence_reportability_status_ebce_ft"] == "reportable temporal persistence" for s in specs])
    assert reportable.sum() == 39
    above = np.array([s["functional_profile_status_ebce_ft"] != "insufficient evidence" for s in specs])
    assert above.sum() == 64
    np.testing.assert_array_equal(average_ranks_rows([[3, 1, 1, 4], [2, 2, 2, 2]]),
                                  [[3, 1.5, 1.5, 4], [2.5, 2.5, 2.5, 2.5]])
    np.testing.assert_allclose(rho_rows([[1, 2, 2, 4]], [[4, 2, 2, 1]]), [-1])

    # Four explicit independent substreams; within a stream, both reviewers and
    # all labels/definitions use exactly the same paired case-index draws.
    streams = [np.random.default_rng(s) for s in np.random.SeedSequence(SEED).spawn(4)]
    draws = {
        "paired_case": draw_indices(streams[0], 72),
        "fixed_27_strata": draw_indices(streams[1], 72, strata),
    }
    subset_draws = {
        "paired_case": draw_indices(streams[2], 39),
        "fixed_observed_reportable_strata": draw_indices(streams[3], 39, strata[reportable]),
    }
    assert all(ix.shape == (REPLICATES, 72) for ix in draws.values())
    for name, expected in strata_counts.items():
        assert np.all((strata[draws["fixed_27_strata"]] == name).sum(axis=1) == expected)
    reportable_strata_counts = Counter(strata[reportable].tolist())
    for name, expected in reportable_strata_counts.items():
        assert np.all((strata[reportable][subset_draws["fixed_observed_reportable_strata"]] == name).sum(axis=1) == expected)

    label_rows, decomposition, alignment = [], [], []
    ones = np.ones(72, dtype=int)
    system_n = system.sum(axis=1)
    for reviewer, reference in reviewers.items():
        tp = (system & reference).sum(axis=1)
        fp = (system & ~reference).sum(axis=1)
        fn = (~system & reference).sum(axis=1)
        ref_n = reference.sum(axis=1)
        for dimension, selector in [("micro_B-F", slice(None))] + [(d, i) for i, d in enumerate(DIMENSIONS)]:
            ss, rr = system[:, selector], reference[:, selector]
            TP, FP, FN = int((ss & rr).sum()), int((ss & ~rr).sum()), int((~ss & rr).sum())
            label_rows.append({"reviewer": reviewer, "function": dimension, "n_cases": 72,
                               "TP": TP, "FP": FP, "FN": FN, "system_labels": TP + FP,
                               "reference_labels": TP + FN,
                               "precision": TP / (TP + FP) if TP + FP else None,
                               "recall": TP / (TP + FN) if TP + FN else None})
        both_empty = (system_n == 0) & (ref_n == 0)
        exact = (system == reference).all(axis=1)
        union = (system | reference).sum(axis=1)
        nonempty = system_n > 0
        categories = {
            "both_function_sets_empty": both_empty,
            "system_empty_reference_nonempty": (system_n == 0) & (ref_n > 0),
            "system_nonempty_reference_empty": nonempty & (ref_n == 0),
            "both_nonempty_exact": nonempty & exact,
            "both_nonempty_not_exact": nonempty & (ref_n > 0) & ~exact,
        }
        assert sum(int(v.sum()) for v in categories.values()) == 72
        for category, mask in categories.items():
            decomposition.append({"reviewer": reviewer, "category": category, "count": int(mask.sum()),
                                  "n_cases": 72, "note": "Function-set emptiness is not evidence-status agreement."})
        for scheme, ix in draws.items():
            definitions = [
                ("micro_precision", tp, system_n, "No label-wise independent resampling."),
                ("micro_recall", tp, ref_n, "Reference is each reviewer, not ground truth."),
                ("exact_function_set_all_cases", exact, ones, "Both-empty function sets count as exact."),
                ("exact_function_set_system_nonempty", exact & nonempty, nonempty, "Conditions on 50 nonempty system outputs."),
                ("exact_function_set_either_nonempty", exact & (union > 0), union > 0, "Excludes both-empty pairs only."),
                ("any_function_overlap_or_both_empty", (tp > 0) | both_empty, ones, "Both-empty does not establish matching stopping reasons."),
                ("system_set_containment_all_cases", fp == 0, ones, "Empty system sets count as contained."),
                ("system_set_containment_system_nonempty", (fp == 0) & nonempty, nonempty, "Conditions on 50 nonempty system outputs."),
            ]
            for name, num, den, note in definitions:
                alignment.append(rate_row(reviewer, name, num, den, ix, scheme, note))

    sufficiency = []
    for reviewer in ("A", "B"):
        sufficient = np.array([row[f"{reviewer}_suff"].strip().lower() for row in rows])
        assert set(sufficient) <= {"sufficient", "partially sufficient", "insufficient"}
        for definition, qualified in (
            ("original_sufficient_or_partial", sufficient != "insufficient"),
            ("strict_sufficient_only", sufficient == "sufficient"),
        ):
            a, b = int((above & qualified).sum()), int((above & ~qualified).sum())
            c, d = int((~above & qualified).sum()), int((~above & ~qualified).sum())
            for scheme, ix in draws.items():
                rates_above = rate_boot(above & qualified, above, ix)
                rates_below = rate_boot(~above & qualified, ~above, ix)
                rd_ci = interval(rates_above - rates_below)
                agreement_ci = interval(((above == qualified)[ix]).mean(axis=1))
                sufficiency.append({
                    "reviewer": reviewer, "sufficiency_definition": definition,
                    "bootstrap_scheme": scheme, "n_cases": 72,
                    "above_qualified": a, "above_unqualified": b,
                    "below_qualified": c, "below_unqualified": d,
                    "qualified_above_rate": a / (a + b), "qualified_below_rate": c / (c + d),
                    "gate_status_agreement_count": a + d, "gate_status_agreement": (a + d) / 72,
                    **{"agreement_" + k: v for k, v in agreement_ci.items()},
                    "risk_difference_above_minus_below": a / (a + b) - c / (c + d),
                    **{"risk_difference_" + k: v for k, v in rd_ci.items()},
                    "fisher_two_sided_p": fisher_two_sided(a, b, c, d),
                    "note": "Gate-status agreement compares binary reviewer sufficiency with the EBCE evidence gate: functional status 'insufficient evidence' denotes below gate; separate from function sets.",
                })

    archived = archive.csv("phase1_metrics")
    persistence_rows = []
    for sample, mask, sample_draws in (
        ("all_locked_cases_raw_score", np.ones(72, dtype=bool), draws),
        ("reportable_only_raw_score", reportable, subset_draws),
    ):
        x = persistence[mask]
        for reviewer, rating in ratings.items():
            y = rating[mask]
            estimate = float(rho_rows(x[None, :], y[None, :])[0])
            old = next(r for r in archived if r["component"] == f"Persistence {reviewer}" and r["metric"] == "PersistenceScore-rating Spearman")
            if sample == "all_locked_cases_raw_score":
                assert int(old["n"]) == 72
                assert abs(estimate - float(old["estimate"])) < 1e-12
            for scheme, ix in sample_draws.items():
                ci = interval(rho_rows(x[ix], y[ix]))
                persistence_rows.append({
                    "sample": sample, "reviewer": reviewer, "bootstrap_scheme": scheme,
                    "n_cases": len(x), "rho": estimate, **ci,
                    "raw_score_unique_values": int(len(np.unique(x))),
                    "rating_unique_values": int(len(np.unique(y))),
                    "missing_pairs": 0,
                    "archived_rho": float(old["estimate"]) if len(x) == 72 else None,
                    "archived_ci_low": float(old["ci_low"]) if len(x) == 72 else None,
                    "archived_ci_high": float(old["ci_high"]) if len(x) == 72 else None,
                    "note": "Average ranks handle ties. Original 72-case analysis includes unreportable raw scores; reportable-only analysis is post-validation sensitivity.",
                })

    # Independently rebuild every original aggregate metric and verify the saved
    # result; never invoke the original script's file-writing main().
    original_rows = read_csv(ORIGINAL)
    rebuilt = algorithms.blinded_metrics()
    old_index = {(r["group"], r["reviewer"], r["metric"]): r for r in original_rows}
    assert len(rebuilt) == len(original_rows)
    for row in rebuilt:
        old = old_index[(row["group"], row["reviewer"], row["metric"])]
        for field in ("count", "n", "estimate", "ci_low", "ci_high"):
            if row[field] != "":
                assert math.isclose(float(row[field]), float(old[field]), rel_tol=1e-12, abs_tol=1e-12)
    # Count identities are checked without reading or emitting canonical IDs.
    assert label_rows[0]["TP"] == 63 and label_rows[0]["FP"] == 0 and label_rows[0]["FN"] == 70
    assert label_rows[6]["TP"] == 61 and label_rows[6]["FP"] == 2 and label_rows[6]["FN"] == 50
    assert decomposition[0]["count"] == 15 and decomposition[3]["count"] == 17
    assert all(r["ci_low"] == r["ci_high"] == 1 for r in alignment if r["reviewer"] == "A" and r["metric"] == "micro_precision")

    strata_rows = [{"selection_stratum": name, "n_cases": count, "singleton": count == 1,
                    "reportable_cases": int(((strata == name) & reportable).sum())}
                   for name, count in sorted(strata_counts.items())]
    outputs = {
        "metrics_label_counts.csv": label_rows,
        "metrics_case_decomposition.csv": decomposition,
        "metrics_function_alignment.csv": alignment,
        "metrics_sufficiency.csv": sufficiency,
        "metrics_persistence.csv": persistence_rows,
        "metrics_strata.csv": strata_rows,
    }
    OUT.mkdir(parents=True, exist_ok=True)
    for name, values in outputs.items():
        write_csv(name, values)
    singleton_count = sum(v == 1 for v in strata_counts.values())
    readme = f"""# Locked-case metric diagnostics

Post-validation diagnostics created on 2026-09-13. No frozen thresholds, cases,
input files, original estimates, original intervals, manuscript or figures are changed.
Run `python -B src/deep_review_metrics_diagnostics.py` from the package root.
Requires NumPy; Fisher uses the original exact enumeration and Spearman uses
Pearson correlation of average ranks with ties reranked in every replicate.

## Inputs and verification

All analytical inputs come from this package's pseudonymized derivatives of the
July 30 research archive. The coded Phase 1 vector and holdout specification
contain exactly the same 72 distinct cases; all are used. Original valid workbook
returns were verified against the case vectors and original lock during package
assembly. The released vectors preserve Supported-only labels, sufficiency,
primary and persistence-rating fields. Runtime validation checks released file
hashes and vector correspondence; it cannot recheck the withheld workbooks.
The original {len(original_rows)} aggregate metrics reproduce within 1e-12. Original
72-case persistence rho and its n reproduce; archived intervals remain in the
persistence CSV next to new intervals, whose seed and percentile definition differ.
The summary JSON records released input hashes and software versions without
source identities. Expected aggregate CSVs are regression references only.
Existing metric function bodies are reused with an in-memory released-input
reader, excluding their legacy path setup and main.

## Bootstrap

Seed: {SEED}; {REPLICATES:,} replicates per analysis and scheme; 95% percentile
intervals use NumPy linear-interpolated 2.5th and 97.5th percentiles. SeedSequence
spawns four streams in order: ordinary 72, fixed-stratum 72, ordinary 39, fixed
observed-stratum 39. Every draw carries a case's entire B-F vector, both reviewers,
scores, gate and ratings together. The same case draws are reused across reviewers
and definitions. No labels or reviewers are independently resampled.

The main scheme samples 72 paired cases with replacement. Sensitivity retains
each of the 27 observed selection-stratum sample sizes, including {singleton_count}
singleton strata. Singleton cases are unchanged in every stratified replicate:
these intervals do not represent uncertainty about unobserved cases in those strata.
For reportable-only sensitivity, 39 pairs are resampled, with an additional fixed
observed-stratum version. Undefined replicate ratios/correlations are excluded
only from that metric's interval and their counts are reported. In ordinary draws,
the below-gate subgroup can occasionally be absent, making risk difference undefined.
The reportable subset has {len(reportable_strata_counts)} observed strata, including
{sum(v == 1 for v in reportable_strata_counts.values())} singleton strata; its fixed
stratum sizes are verified separately in every replicate.

These are descriptive case-sample uncertainty diagnostics for a purposive holdout,
not population-prevalence estimates or probability-sample confidence guarantees.
Any cross-project dependence between developers is not addressed by case resampling.

## Metric conventions and boundaries

Micro TP/FP/FN pool function labels but resample complete cases. Each reviewer is a
separate reference, not an adjudicated ground truth. A has no observed false-positive
system labels, so every resample has precision 1 and the percentile interval is
[1,1]. This boundary degeneracy cannot establish perfect population precision or
exclude false positives in unseen cases. Original Wilson intervals are retained.

Exact set matching counts two empty function sets as equal. Empty sets include
different stopping situations, so they do not by themselves demonstrate agreement
on evidence status. The decomposition separates both-empty pairs from exact
nonempty pairs; containment of an empty system set is explicitly vacuous. Gate-status
agreement is analyzed separately as agreement between above/below the EBCE
evidence gate and a binary sufficiency judgment. Operationally,
functional status 'insufficient evidence' denotes below the EBCE evidence gate;
the other statuses denote above it, matching the original archived analysis.

Original sufficiency counts sufficient OR partially sufficient as qualified;
strict sensitivity counts sufficient only. The 2x2 table is above/below gate by
qualified/unqualified. Risk difference is qualified proportion above minus below
the gate. Fisher tests are two-sided, probability-ordered, and use the observed
table. Their four p-values are unadjusted descriptive diagnostics; no confirmatory
multiple-testing claim is made and no definition is selected from significance.

The original persistence association uses raw scores for all 72 cases: 39 reportable,
25 insufficient temporal, and 8 insufficient general evidence. The reportable-only
analysis conditions on 39 observed reportable cases; all have complete scores and
ratings. Neither analysis substitutes unavailable scores, imputes data, excludes
outliers, or treats missing reportable outputs as zero. Ranks handle rating ties;
normality is not required. The code checks finite data, rating range, ranks, nonzero
rank variance, case correspondence, and fixed-stratum sizes. Selection and gate
conditioning limit interpretation of differences between the two correlations.

## Files

- metrics_label_counts.csv: micro and per-function TP/FP/FN and denominators.
- metrics_case_decomposition.csv: five disjoint function-set categories summing to 72.
- metrics_function_alignment.csv: paired-case and fixed-stratum percentile intervals.
- metrics_sufficiency.csv: original/strict counts, agreement, risk difference, Fisher.
- metrics_persistence.csv: all-case/reportable-only rho and interval diagnostics.
- metrics_strata.csv: all 27 stratum sizes and reportable/singleton counts.
- metrics_summary.json: aggregate results, input/output hashes and verification.
"""
    (OUT / "metrics_README.md").write_text(readme, encoding="utf-8")
    archive.verify_unchanged()
    assert sha256(ORIGINAL) == regression_reference_hash
    migration_regression = verify_tables_unchanged(OUT, previous_tables)
    summary = {
        "analysis_status": "post-validation diagnostic; original metrics retained",
        "seed": SEED, "replicates": REPLICATES, "percentile_method": "linear",
        "software": {"python": platform.python_version(), "numpy": np.__version__},
        "verification": {"all_72_matched_unique_cases": True, "all_input_hashes_unchanged": True,
                          "all_used_files_match_release_input_manifest": True,
                         "original_aggregate_rows_reproduced": len(original_rows),
                         "original_persistence_rho_reproduced": True,
                         "released_phase1_vectors": locked_workbook_hashes,
                         "missing_persistence_pairs_A": 0, "missing_persistence_pairs_B": 0},
        "n_cases": 72, "n_reportable": 39, "n_strata": len(strata_counts),
        "n_singleton_strata": singleton_count,
        "reportable_subset_n_strata": len(reportable_strata_counts),
        "reportable_subset_n_singleton_strata": sum(v == 1 for v in reportable_strata_counts.values()),
        "reportability_counts": dict(Counter(s["persistence_reportability_status_ebce_ft"] for s in specs)),
        "release_provenance": archive.provenance(),
        "regression_references": {str(ORIGINAL.relative_to(ROOT)): {"sha256": regression_reference_hash, "role": "historical aggregate regression only; never primary analytical input"}},
        "provenance_migration_regression": migration_regression,
        "code_dependencies": {"existing_metric_algorithms": algorithm_dependency, "archive_input_helper_sha256": sha256(Path(__file__).with_name("complete_archive_inputs.py"))},
        "script_sha256": sha256(Path(__file__)),
        "output_sha256": {name: sha256(OUT / name) for name in [*outputs, "metrics_README.md"]},
        "label_counts": label_rows, "empty_case_decomposition": decomposition,
        "alignment": alignment, "sufficiency": sufficiency, "persistence": persistence_rows,
    }
    (OUT / "metrics_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2, allow_nan=False), encoding="utf-8")
    print(json.dumps({"verification": summary["verification"], "n_singleton_strata": singleton_count,
                      "micro": [r for r in alignment if r["metric"] in {"micro_precision", "micro_recall"}],
                      "persistence": persistence_rows, "sufficiency": sufficiency}, ensure_ascii=False, indent=2, allow_nan=False))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=OUT)
    main(parser.parse_args().output_dir)

"""Close three reviewer-facing evidence gaps with existing frozen EBCE data.

This script performs post-validation diagnostics only. It does not alter the
frozen construct specification, tune any threshold against the holdout, or use
Phase 2 revealed-output judgments. Outputs are aggregate and contain no names
or canonical developer identifiers.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import math
import platform
from copy import deepcopy
from pathlib import Path

import numpy as np

from complete_archive_inputs import CompleteArchive, digest


ROOT = Path(__file__).resolve().parents[1]
# Logical input names retain the frozen calculations. Released inputs are
# pseudonymized derivatives, verified against the package input manifest.
DATA = "official_output"
PROXY = "proxy_counts"
PROXY_OOF = "proxy_oof"
AUTHOR_MAP = "holdout_map"
PHASE1 = "phase1_cases"
OLD_FREEZE = "original_parameters"
REVISED_FREEZE = "specification"
OUT = ROOT / "outputs" / "diagnostics"
REFERENCE_DIR = ROOT / "expected" / "diagnostics"
SEED = 20260727
DIMENSIONS = "BCDEF"
_ARCHIVE: CompleteArchive | None = None

# CompleteArchive.read validates transformed release hashes, not the different
# original author-archive bytes. Frozen decision rules remain unchanged.
LOGICAL_INPUTS = (DATA, PROXY, PROXY_OOF, AUTHOR_MAP, PHASE1, OLD_FREEZE, REVISED_FREEZE)
OUTPUT_NAMES = (
    "threshold_sensitivity_extended.csv",
    "architecture_ablation_study_frame.csv",
    "architecture_ablation_holdout.csv",
    "architecture_ablation_proxy.csv",
    "threshold_provenance.csv",
    "sampling_frame_audit.csv",
)


def archive_inputs() -> CompleteArchive:
    global _ARCHIVE
    if _ARCHIVE is None:
        _ARCHIVE = CompleteArchive()
    return _ARCHIVE


def read_csv(path: Path | str) -> list[dict[str, str]]:
    if isinstance(path, str) and path in LOGICAL_INPUTS:
        return archive_inputs().csv(path)
    path = Path(path)
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def write_csv(path: Path, rows: list[dict[str, object]], fields: list[str] | None = None) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if fields is None:
        fields = []
        for row in rows:
            for key in row:
                if key not in fields:
                    fields.append(key)
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def fnum(row: dict[str, str], field: str, default: float = 0.0) -> float:
    value = row.get(field, "")
    return default if value in ("", None) else float(value)


def inum(row: dict[str, str], field: str, default: int = 0) -> int:
    return int(fnum(row, field, default))


def is_bot(row: dict[str, str]) -> bool:
    return row.get("bot_flag", "").strip().lower() in {"1", "true", "yes", "y"}


def parse_set(value: str, allowed: str = DIMENSIONS) -> set[str]:
    return {
        token.strip()
        for token in str(value or "").replace(",", ";").split(";")
        if token.strip() in set(allowed)
    }


def jaccard(left: set[str], right: set[str]) -> float:
    union = left | right
    return len(left & right) / len(union) if union else 1.0


# ---------------------------------------------------------------------------
# 1. Extended threshold sensitivity
# ---------------------------------------------------------------------------

BASE = {
    "min_total": 3,
    "min_complete": 2,
    "min_dates": 2,
    "min_h5": 0.60,
    "conf_floor": 0.40,
    "functional_floor": 0.30,
    "mixed_delta": 0.07,
    "p_months": 3,
    "p_span": 60,
    "p_total": 5,
    # Conservative sensitivity constraints are applied in addition to the
    # frozen semantic gates. A blank constraint retains the frozen gate.
    "extra_gate": {},
}


def scenario(name: str, family: str, interpretation: str, **updates: object) -> dict[str, object]:
    spec = deepcopy(BASE)
    spec.update(updates)
    spec["scenario"] = name
    spec["family"] = family
    spec["interpretation"] = interpretation
    return spec


SCENARIOS = [
    scenario("Baseline", "Validated specification", "Frozen evaluated rules"),
    scenario("Total events 2", "General observability", "Liberal total-event requirement", min_total=2),
    scenario("Total events 5", "General observability", "Conservative total-event requirement", min_total=5),
    scenario("Complete events 1", "General observability", "Liberal completeness requirement", min_complete=1),
    scenario("Complete events 3", "General observability", "Conservative completeness requirement", min_complete=3),
    scenario("Distinct dates 1", "General observability", "Liberal temporal-distribution requirement", min_dates=1),
    scenario("Distinct dates 3", "General observability", "Conservative temporal-distribution requirement", min_dates=3),
    scenario("H5 floor 0.50", "Identity reliability", "Liberal identity-reliability floor", min_h5=0.50),
    scenario("H5 floor 0.70", "Identity reliability", "Conservative identity-reliability floor", min_h5=0.70),
    scenario("CONF floor 0.35", "Evidence condition", "Liberal evidence-condition floor", conf_floor=0.35),
    scenario("CONF floor 0.45", "Evidence condition", "Conservative evidence-condition floor", conf_floor=0.45),
    scenario("Functional floor 0.25", "Functional assignment", "Liberal functional-score floor", functional_floor=0.25),
    scenario("Functional floor 0.35", "Functional assignment", "Conservative functional-score floor", functional_floor=0.35),
    scenario("Mixed delta 0.05", "Functional assignment", "Narrow mixed-membership tolerance", mixed_delta=0.05),
    scenario("Mixed delta 0.10", "Functional assignment", "Broad mixed-membership tolerance", mixed_delta=0.10),
    scenario("B direct events 4", "Function-specific support", "Conservative issue-response repetition", extra_gate={"B_events": 4}),
    scenario("B distinct issues 3", "Function-specific support", "Conservative issue-response object breadth", extra_gate={"B_objects": 3}),
    scenario("C direct events 3", "Function-specific support", "Conservative gatekeeping repetition", extra_gate={"C_events": 3}),
    scenario("C distinct MRs 3", "Function-specific support", "Conservative gatekeeping object breadth", extra_gate={"C_objects": 3}),
    scenario("D direct events 3", "Function-specific support", "Conservative delivery-closure repetition", extra_gate={"D_events": 3}),
    scenario("D distinct objects 3", "Function-specific support", "Conservative delivery-closure object breadth", extra_gate={"D_objects": 3}),
    scenario("E direct events 3", "Function-specific support", "Conservative institutional-maintenance repetition", extra_gate={"E_events": 3}),
    scenario("E distinct objects 3", "Function-specific support", "Conservative institutional-maintenance object breadth", extra_gate={"E_objects": 3}),
    scenario("F direct events 3", "Function-specific support", "Conservative ecosystem-bridge repetition", extra_gate={"F_events": 3}),
    scenario("F bridge objects 3", "Function-specific support", "Conservative bridge-object breadth", extra_gate={"F_objects": 3}),
    scenario("F projects 3", "Function-specific support", "Conservative cross-project breadth", extra_gate={"F_projects": 3}),
    scenario("Persistence liberal", "Temporal reportability", "2 months, 30 days, 3 events", p_months=2, p_span=30, p_total=3),
    scenario("Persistence conservative", "Temporal reportability", "4 months, 90 days, 10 events", p_months=4, p_span=90, p_total=10),
]


def frozen_gate(row: dict[str, str], dimension: str) -> bool:
    return row.get(f"{dimension}_gate_frozen_ebce_ft", "0") == "1"


def passes_extra_gate(row: dict[str, str], dimension: str, extra: dict[str, int]) -> bool:
    fields = {
        "B": ("B_direct_event_count", "B_distinct_issue_count", None),
        "C": ("C_direct_event_count", "C_distinct_mr_count", None),
        "D": ("D_direct_event_count", "D_distinct_object_count", None),
        "E": ("E_direct_event_count", "E_distinct_object_count", None),
        "F": ("F_direct_event_count", "F_distinct_bridge_count", "project_count"),
    }
    event_field, object_field, project_field = fields[dimension]
    if inum(row, event_field) < extra.get(f"{dimension}_events", 0):
        return False
    if inum(row, object_field) < extra.get(f"{dimension}_objects", 0):
        return False
    if project_field and inum(row, project_field) < extra.get(f"{dimension}_projects", 0):
        return False
    return True


def evaluate_row(row: dict[str, str], spec: dict[str, object]) -> dict[str, object]:
    bot = is_bot(row)
    general = (
        not bot
        and inum(row, "total_events") >= int(spec["min_total"])
        and inum(row, "complete_events") >= int(spec["min_complete"])
        and inum(row, "distinct_event_dates") >= int(spec["min_dates"])
        and fnum(row, "H5_identity_resolution_reliability") >= float(spec["min_h5"])
    )
    formal = general and fnum(row, "CONF_recomputed_ebce_ft") >= float(spec["conf_floor"])
    eligible: list[tuple[str, float]] = []
    extra = spec["extra_gate"]
    assert isinstance(extra, dict)
    if formal:
        for dimension in DIMENSIONS:
            score = fnum(row, f"{dimension}_score_v2")
            if (
                frozen_gate(row, dimension)
                and passes_extra_gate(row, dimension, extra)
                and score >= float(spec["functional_floor"])
            ):
                eligible.append((dimension, score))
    if eligible:
        top = max(score for _, score in eligible)
        membership = {
            dimension
            for dimension, score in eligible
            if top - score <= float(spec["mixed_delta"]) + 1e-12
        }
        status = "mixed" if len(membership) > 1 else "single"
    else:
        membership = set()
        status = "bot" if bot else "unclassified" if formal else "insufficient"
    persistence = (
        formal
        and inum(row, "active_months") >= int(spec["p_months"])
        and inum(row, "presence_span_days") >= int(spec["p_span"])
        and inum(row, "total_events") >= int(spec["p_total"])
    )
    return {
        "general": general,
        "formal": formal,
        "membership": membership,
        "status": status,
        "persistence": persistence,
    }


def threshold_sensitivity(rows: list[dict[str, str]]) -> list[dict[str, object]]:
    evaluated = [[evaluate_row(row, spec) for row in rows] for spec in SCENARIOS]
    baseline = evaluated[0]
    output: list[dict[str, object]] = []
    for spec, states in zip(SCENARIOS, evaluated):
        interpreted = sum(bool(state["membership"]) for state in states)
        membership_changes = sum(
            state["membership"] != base["membership"] for state, base in zip(states, baseline)
        )
        status_changes = sum(state["status"] != base["status"] for state, base in zip(states, baseline))
        persistence_changes = sum(
            state["persistence"] != base["persistence"] for state, base in zip(states, baseline)
        )
        output.append(
            {
                "scenario": spec["scenario"],
                "family": spec["family"],
                "interpretation": spec["interpretation"],
                "general_eligible": sum(bool(state["general"]) for state in states),
                "formal_eligible": sum(bool(state["formal"]) for state in states),
                "functionally_interpreted": interpreted,
                "single": sum(state["status"] == "single" for state in states),
                "mixed": sum(state["status"] == "mixed" for state in states),
                "functionally_unclassified": sum(state["status"] == "unclassified" for state in states),
                "insufficient_evidence": sum(state["status"] == "insufficient" for state in states),
                "automation_bot": sum(state["status"] == "bot" for state in states),
                "persistence_reportable": sum(bool(state["persistence"]) for state in states),
                "gained_interpreted": sum(
                    bool(state["membership"]) and not bool(base["membership"])
                    for state, base in zip(states, baseline)
                ),
                "dropped_interpreted": sum(
                    not bool(state["membership"]) and bool(base["membership"])
                    for state, base in zip(states, baseline)
                ),
                "status_change_n": status_changes,
                "membership_change_n": membership_changes,
                "assignment_change_rate": membership_changes / len(rows),
                "mean_membership_jaccard": float(
                    np.mean(
                        [
                            jaccard(state["membership"], base["membership"])
                            for state, base in zip(states, baseline)
                        ]
                    )
                ),
                "persistence_status_change_n": persistence_changes,
                "audit_note": (
                    "Function-specific liberal alternatives are not estimated because the archived "
                    "developer substrate preserves frozen semantic gates but not every upstream event-level "
                    "eligibility decision; conservative scenarios add stricter count requirements to those gates."
                    if spec["family"] == "Function-specific support"
                    else ""
                ),
            }
        )
    baseline_row = output[0]
    expected = {
        "general_eligible": 4389,
        "formal_eligible": 4345,
        "functionally_interpreted": 2423,
        "single": 2203,
        "mixed": 220,
        "functionally_unclassified": 1922,
        "insufficient_evidence": 9125,
        "automation_bot": 31,
        "persistence_reportable": 2476,
    }
    for key, value in expected.items():
        if baseline_row[key] != value:
            raise RuntimeError(f"Baseline mismatch for {key}: {baseline_row[key]} != {value}")
    return output


# ---------------------------------------------------------------------------
# 2. Decision-architecture ablation on the study frame and blinded holdout
# ---------------------------------------------------------------------------

def ungated_membership(row: dict[str, str]) -> set[str]:
    if is_bot(row):
        return set()
    direct = {
        "B": inum(row, "B_direct_event_count") >= 3 and inum(row, "B_distinct_issue_count") >= 2,
        "C": inum(row, "C_direct_event_count") >= 2 and inum(row, "C_distinct_mr_count") >= 2,
        "D": inum(row, "D_direct_event_count") >= 2 and inum(row, "D_distinct_object_count") >= 2,
        "E": inum(row, "E_direct_event_count") >= 2 and inum(row, "E_distinct_object_count") >= 2,
        "F": (
            inum(row, "F_direct_event_count") >= 2
            and inum(row, "F_distinct_bridge_count") >= 2
            and inum(row, "project_count") >= 2
        ),
    }
    eligible = [
        (dimension, fnum(row, f"{dimension}_score_v2"))
        for dimension in DIMENSIONS
        if direct[dimension] and fnum(row, f"{dimension}_score_v2") >= 0.30
    ]
    if not eligible:
        return set()
    top = max(score for _, score in eligible)
    return {dimension for dimension, score in eligible if top - score <= 0.07 + 1e-12}


def architecture_sets(row: dict[str, str]) -> dict[str, set[str]]:
    return {
        "Initial A-F raw": parse_set(row.get("profile_membership_dimensions_v2_2", ""), "ABCDEF"),
        "Initial B-F subset": parse_set(row.get("profile_membership_dimensions_v2_2", ""), DIMENSIONS),
        "Revised B-F without general/CONF gates": ungated_membership(row),
        "Full EBCE": parse_set(row.get("functional_membership_dimensions_ebce_ft", ""), DIMENSIONS),
    }


def study_frame_architecture(rows: list[dict[str, str]]) -> list[dict[str, object]]:
    names = [
        "Initial A-F raw",
        "Initial B-F subset",
        "Revised B-F without general/CONF gates",
        "Full EBCE",
    ]
    output: list[dict[str, object]] = []
    for name in names:
        interpreted = unclassified = insufficient = bots = mixed = single = 0
        for row in rows:
            sets = architecture_sets(row)
            membership = sets[name]
            if is_bot(row):
                bots += 1
            elif name == "Revised B-F without general/CONF gates":
                if membership:
                    interpreted += 1
                    mixed += len(membership) > 1
                    single += len(membership) == 1
                else:
                    unclassified += 1
            elif name == "Full EBCE":
                status = row["functional_profile_status_ebce_ft"]
                if status in {"single functional interpretation", "mixed functional interpretation"}:
                    interpreted += 1
                    mixed += status == "mixed functional interpretation"
                    single += status == "single functional interpretation"
                elif status == "functionally unclassified":
                    unclassified += 1
                else:
                    insufficient += 1
            else:
                formal = row.get("formal_confidence_gate_v2_2", "0") == "1"
                if not formal:
                    insufficient += 1
                elif membership:
                    interpreted += 1
                    mixed += len(membership) > 1
                    single += len(membership) == 1
                else:
                    unclassified += 1
        output.append(
            {
                "architecture": name,
                "n": len(rows),
                "functionally_interpreted": interpreted,
                "functional_coverage_rate": interpreted / len(rows),
                "single": single,
                "mixed": mixed,
                "functionally_unclassified": unclassified,
                "insufficient_evidence": insufficient,
                "automation_bot": bots,
            }
        )
    return output


def architecture_holdout(rows: list[dict[str, str]]) -> list[dict[str, object]]:
    by_id = {row["canonical_developer_id"]: row for row in rows}
    mapped = read_csv(AUTHOR_MAP)
    phase = {row["case_id"]: row for row in read_csv(PHASE1)}
    if len(mapped) != 72 or set(phase) != {row["case_id"] for row in mapped}:
        raise RuntimeError("Holdout map and locked Phase 1 file must align on 72 cases")
    architectures: dict[str, dict[str, set[str]]] = {
        "Initial A-F raw": {},
        "Initial B-F subset": {},
        "Revised B-F without general/CONF gates": {},
        "Full EBCE": {},
    }
    for item in mapped:
        case_id = item["case_id"]
        sets = architecture_sets(by_id[item["canonical_developer_id"]])
        sets["Full EBCE"] = parse_set(phase[case_id]["spec_set"], DIMENSIONS)
        for name in architectures:
            architectures[name][case_id] = sets[name]

    output: list[dict[str, object]] = []
    for name, system_by_case in architectures.items():
        for reviewer in ("A", "B"):
            exact = overlap = system_contained = expert_contained = 0
            true_positive = system_positive = expert_positive = 0
            unsupported_cases = omitted_cases = 0
            jaccards: list[float] = []
            for case_id, system in system_by_case.items():
                expert = parse_set(phase[case_id][f"{reviewer}_set"], DIMENSIONS)
                exact += system == expert
                overlap += (not system and not expert) or bool(system & expert)
                system_contained += system <= expert
                expert_contained += expert <= system
                unsupported_cases += bool(system - expert)
                omitted_cases += bool(expert - system)
                true_positive += len(system & expert)
                system_positive += len(system)
                expert_positive += len(expert)
                jaccards.append(jaccard(system, expert))
            output.append(
                {
                    "architecture": name,
                    "reviewer": reviewer,
                    "n": len(system_by_case),
                    "functional_coverage": sum(bool(value) for value in system_by_case.values()),
                    "exact_set_n": exact,
                    "exact_set_rate": exact / len(system_by_case),
                    "overlap_or_joint_stop_n": overlap,
                    "overlap_or_joint_stop_rate": overlap / len(system_by_case),
                    "mean_jaccard": float(np.mean(jaccards)),
                    "system_set_containment_rate": system_contained / len(system_by_case),
                    "expert_set_containment_rate": expert_contained / len(system_by_case),
                    "micro_precision": true_positive / system_positive if system_positive else math.nan,
                    "micro_recall": true_positive / expert_positive if expert_positive else math.nan,
                    "unsupported_addition_cases": unsupported_cases,
                    "omitted_function_cases": omitted_cases,
                }
            )
    return output


# ---------------------------------------------------------------------------
# 3. Feature-content ablation using the frozen proxy design
# ---------------------------------------------------------------------------

PROXY_MODELS = {
    "P1 Activity breadth": [
        "activity_intensity",
        "log_total_events",
        "log_project_count",
        "log_active_months",
    ],
    "P2 + conventional CoreGCS": [
        "activity_intensity",
        "log_total_events",
        "log_project_count",
        "log_active_months",
        "CoreGCS",
    ],
    "P3 + initial A-F dimensions": [
        "activity_intensity",
        "log_total_events",
        "log_project_count",
        "log_active_months",
        "A",
        "B",
        "C",
        "D",
        "E",
        "F",
    ],
    "P4 + revised B-F dimensions": [
        "activity_intensity",
        "log_total_events",
        "log_project_count",
        "log_active_months",
        "B",
        "C",
        "D",
        "E",
        "F",
    ],
    "P5 + PersistenceScore": [
        "activity_intensity",
        "log_total_events",
        "log_project_count",
        "log_active_months",
        "B",
        "C",
        "D",
        "E",
        "F",
        "PersistenceScore",
    ],
    "P6 + CONF": [
        "activity_intensity",
        "log_total_events",
        "log_project_count",
        "log_active_months",
        "B",
        "C",
        "D",
        "E",
        "F",
        "PersistenceScore",
        "CONF",
    ],
}

TARGETS = {
    "Same-environment operational proxy": "target_same",
    "Reviewer-action proxy": "target_reviewer",
    "OSS Compass core milestone": "target_oss",
}


def t_interval(values: list[float]) -> tuple[float, float, float]:
    mean = float(np.mean(values))
    se = float(np.std(values, ddof=1) / math.sqrt(len(values)))
    # All summaries use ten folds, so df=9 and t_.975=2.262157.
    critical = 2.2621571628540993
    return mean, mean - critical * se, mean + critical * se


def sigmoid(values: np.ndarray) -> np.ndarray:
    clipped = np.clip(values, -35.0, 35.0)
    return 1.0 / (1.0 + np.exp(-clipped))


def fit_logistic(train_x: np.ndarray, train_y: np.ndarray, test_x: np.ndarray) -> np.ndarray:
    """L2-regularized logistic regression matching the frozen C=1 design.

    Scaling is fitted on each training fold. The intercept is unpenalized and
    Newton updates minimize summed log loss plus 0.5*||beta||^2, the same
    regularization scale used by the archived sklearn specification.
    """

    mean = np.mean(train_x, axis=0)
    scale = np.std(train_x, axis=0)
    scale[scale == 0] = 1.0
    train = (train_x - mean) / scale
    test = (test_x - mean) / scale
    train = np.column_stack([np.ones(len(train)), train])
    test = np.column_stack([np.ones(len(test)), test])
    beta = np.zeros(train.shape[1], dtype=float)
    penalty = np.eye(train.shape[1], dtype=float)
    penalty[0, 0] = 0.0
    for _ in range(100):
        probability = sigmoid(train @ beta)
        weight = np.maximum(probability * (1.0 - probability), 1e-10)
        gradient = train.T @ (probability - train_y) + penalty @ beta
        hessian = train.T @ (train * weight[:, None]) + penalty
        step = np.linalg.solve(hessian + np.eye(len(beta)) * 1e-10, gradient)
        beta -= step
        if float(np.max(np.abs(step))) < 1e-10:
            break
    return sigmoid(test @ beta)


def rank_average(values: np.ndarray) -> np.ndarray:
    order = np.argsort(values, kind="mergesort")
    ranks = np.empty(len(values), dtype=float)
    start = 0
    while start < len(values):
        end = start + 1
        while end < len(values) and values[order[end]] == values[order[start]]:
            end += 1
        ranks[order[start:end]] = (start + 1 + end) / 2.0
        start = end
    return ranks


def roc_auc(outcome: np.ndarray, probability: np.ndarray) -> float:
    positive = outcome == 1
    n_positive = int(np.sum(positive))
    n_negative = len(outcome) - n_positive
    ranks = rank_average(probability)
    return float(
        (np.sum(ranks[positive]) - n_positive * (n_positive + 1) / 2)
        / (n_positive * n_negative)
    )


def average_precision(outcome: np.ndarray, probability: np.ndarray) -> float:
    order = np.argsort(-probability, kind="mergesort")
    sorted_y = outcome[order]
    cumulative = np.cumsum(sorted_y)
    positive_positions = np.flatnonzero(sorted_y == 1)
    return float(np.mean(cumulative[positive_positions] / (positive_positions + 1)))


def binary_log_loss(outcome: np.ndarray, probability: np.ndarray) -> float:
    p = np.clip(probability, 1e-15, 1.0 - 1e-15)
    return float(-np.mean(outcome * np.log(p) + (1 - outcome) * np.log(1 - p)))


def brier(outcome: np.ndarray, probability: np.ndarray) -> float:
    return float(np.mean((outcome - probability) ** 2))


def proxy_ablation(rows: list[dict[str, str]]) -> list[dict[str, object]]:
    proxy = {row["canonical_developer_id"]: row for row in read_csv(PROXY)}
    formal = [
        row
        for row in rows
        if row.get("formal_evidence_condition_gate_ebce_ft", "0") == "1" and not is_bot(row)
    ]
    records: list[dict[str, float | int]] = []
    for row in formal:
        p = proxy.get(row["canonical_developer_id"], {})
        same_fields = [
            "reviewer_proxy_count",
            "maintainer_like_proxy_count",
            "release_manager_proxy_count",
            "owner_codeowner_artifact_proxy_count",
            "institutional_proxy_count",
            "ecosystem_bridge_proxy_count",
        ]
        record: dict[str, float | int] = {
            "activity_intensity": fnum(row, "activity_intensity_v1"),
            "log_total_events": math.log1p(fnum(row, "total_events")),
            "log_project_count": math.log1p(fnum(row, "project_count")),
            "log_active_months": math.log1p(fnum(row, "active_months")),
            "CoreGCS": fnum(row, "CoreGCS_v2"),
            "PersistenceScore": fnum(row, "PersistenceScore_ebce_ft"),
            "CONF": fnum(row, "CONF_recomputed_ebce_ft"),
            "target_same": int(any(fnum(p, field) > 0 for field in same_fields)),
            "target_reviewer": int(fnum(p, "reviewer_proxy_count") > 0),
            "target_oss": int(fnum(p, "oss_core_milestone_proxy_count") > 0),
        }
        for dimension in "ABCDEF":
            record[dimension] = fnum(row, f"{dimension}_score_v2")
        records.append(record)
    if len(records) != 4345:
        raise RuntimeError(f"Expected 4,345 formal records, found {len(records)}")

    # Reuse the exact developer-level fold assignments from the archived
    # post-validation diagnostic. This preserves comparability while the two
    # new conventional-composite/A--F variants are fitted here.
    fold_source = [
        row
        for row in read_csv(PROXY_OOF)
        if row["model"] == "M2 Activity breadth"
    ]
    fold_maps: dict[str, dict[str, int]] = {}
    outcome_maps: dict[str, dict[str, int]] = {}
    for target_label in TARGETS:
        selected = [row for row in fold_source if row["target"] == target_label]
        fold_maps[target_label] = {
            row["canonical_developer_id"]: int(row["fold"]) for row in selected
        }
        outcome_maps[target_label] = {
            row["canonical_developer_id"]: int(row["outcome"]) for row in selected
        }
    formal_ids = [row["canonical_developer_id"] for row in formal]

    output: list[dict[str, object]] = []
    model_names = list(PROXY_MODELS)
    for target_label, target_field in TARGETS.items():
        fold_id = np.array([fold_maps[target_label][identifier] for identifier in formal_ids], dtype=int)
        y = np.array([outcome_maps[target_label][identifier] for identifier in formal_ids], dtype=int)
        if not np.array_equal(y, np.array([record[target_field] for record in records], dtype=int)):
            raise RuntimeError(f"Proxy outcome mismatch for {target_label}")
        previous_roc = previous_pr = None
        for model_name in model_names:
            fields = PROXY_MODELS[model_name]
            x = np.array([[record[field] for field in fields] for record in records], dtype=float)
            prediction = np.empty(len(y), dtype=float)
            for index in range(10):
                test = fold_id == index
                train = ~test
                prediction[test] = fit_logistic(x[train], y[train], x[test])
            fold_roc: list[float] = []
            fold_pr: list[float] = []
            for index in range(10):
                take = np.where(fold_id == index)[0]
                fold_roc.append(roc_auc(y[take], prediction[take]))
                fold_pr.append(average_precision(y[take], prediction[take]))
            roc_mean, roc_low, roc_high = t_interval(fold_roc)
            pr_mean, pr_low, pr_high = t_interval(fold_pr)
            oof_roc = roc_auc(y, prediction)
            oof_pr = average_precision(y, prediction)
            output.append(
                {
                    "target": target_label,
                    "model": model_name,
                    "n": len(y),
                    "positive_cases": int(y.sum()),
                    "prevalence": float(y.mean()),
                    "oof_roc_auc": oof_roc,
                    "delta_roc_vs_previous": "" if previous_roc is None else oof_roc - previous_roc,
                    "fold_roc_mean": roc_mean,
                    "fold_roc_ci_low": roc_low,
                    "fold_roc_ci_high": roc_high,
                    "oof_pr_auc": oof_pr,
                    "delta_pr_vs_previous": "" if previous_pr is None else oof_pr - previous_pr,
                    "fold_pr_mean": pr_mean,
                    "fold_pr_ci_low": pr_low,
                    "fold_pr_ci_high": pr_high,
                    "oof_log_loss": binary_log_loss(y, prediction),
                    "oof_brier": brier(y, prediction),
                }
            )
            previous_roc, previous_pr = oof_roc, oof_pr
    return output


def provenance_rows() -> list[dict[str, object]]:
    return [
        {
            "rule": "General observability: total/complete/date minima",
            "value": ">=3 total; >=2 complete; >=2 distinct dates",
            "documented_origin": "KY-IPM v2.2 frozen parameters",
            "documented_by": "2026-06-21",
            "origin_type": "Prerevision operational design; process-logic constraint",
            "design_purpose": "Require repeated, attributable, temporally distributed evidence rather than a singleton trace",
            "calibration_boundary": "No archived claim of optimal calibration; evaluated by expanded one-at-a-time sensitivity",
        },
        {
            "rule": "Identity-reliability floor",
            "value": "H5 >=0.60",
            "documented_origin": "KY-IPM v2.2 frozen parameters",
            "documented_by": "2026-06-21",
            "origin_type": "Prerevision engineering/reliability rule",
            "design_purpose": "Prevent weak actor linkage from supporting downstream actor-level claims",
            "calibration_boundary": "Not an identity-match probability; 0.50 and 0.70 are diagnostic alternatives",
        },
        {
            "rule": "Evidence-condition floor",
            "value": "CONF >=0.40",
            "documented_origin": "KY-IPM v2.2 frozen parameters",
            "documented_by": "2026-06-21",
            "origin_type": "Prerevision operational evidence rule",
            "design_purpose": "Apply a non-compensatory lower bound to the geometric evidence-condition composite",
            "calibration_boundary": "Not a probability or optimal cut point; holdout was not used to select it",
        },
        {
            "rule": "B direct-evidence gate",
            "value": ">=3 events across >=2 issues",
            "documented_origin": "Inherited functional gates in revised frozen specification",
            "documented_by": "2026-07-28 freeze; specified before holdout",
            "origin_type": "Function-process logic plus conservative repetition rule",
            "design_purpose": "Require issue-handling repetition and cross-object support",
            "calibration_boundary": "Conservative event/object increases are tested; liberal reconstruction is unavailable from aggregate fields",
        },
        {
            "rule": "C/D/E direct-evidence gates",
            "value": ">=2 events across >=2 relevant objects",
            "documented_origin": "Inherited functional gates in revised frozen specification",
            "documented_by": "2026-07-28 freeze; specified before holdout",
            "origin_type": "Function-process logic plus anti-singleton rule",
            "design_purpose": "Prevent repeated traces on one object or indirect context from creating a broad function",
            "calibration_boundary": "Conservative event/object increases are tested separately for C, D, and E",
        },
        {
            "rule": "F direct-evidence gate",
            "value": ">=2 events; >=2 bridge objects; >=2 projects",
            "documented_origin": "Inherited functional gates in revised frozen specification",
            "documented_by": "2026-07-28 freeze; specified before holdout",
            "origin_type": "Construct-definition logic plus anti-singleton rule",
            "design_purpose": "Require observed cross-project breadth for an ecosystem-bridging claim",
            "calibration_boundary": "Conservative event/object/project increases are tested separately",
        },
        {
            "rule": "Functional score floor",
            "value": ">=0.30",
            "documented_origin": "KY-IPM v2.2 frozen parameters",
            "documented_by": "2026-06-21",
            "origin_type": "Prerevision operational score rule",
            "design_purpose": "Prevent a low normalized score from becoming membership despite a direct-evidence gate",
            "calibration_boundary": "Not a universal construct constant; 0.25 and 0.35 are post-validation diagnostics",
        },
        {
            "rule": "Mixed-membership tolerance",
            "value": "within 0.07 of highest eligible score",
            "documented_origin": "KY-IPM v2.2 frozen parameters",
            "documented_by": "2026-06-21",
            "origin_type": "Prerevision operational ambiguity rule",
            "design_purpose": "Preserve near-tied plural functions without allowing every eligible score into the profile",
            "calibration_boundary": "Not an estimated uncertainty interval; 0.05 and 0.10 are diagnostic alternatives",
        },
        {
            "rule": "Temporal reportability gate",
            "value": ">=3 active months; >=60-day span; >=5 events",
            "documented_origin": "Revised functional-temporal frozen specification",
            "documented_by": "2026-07-28; before holdout",
            "origin_type": "Temporal process logic; recurrence-and-span rule",
            "design_purpose": "Distinguish persistent observation from a short activity burst",
            "calibration_boundary": "2/30/3 and 4/90/10 alternatives diagnose sensitivity; no universal time constant is claimed",
        },
    ]


def sampling_frame_rows() -> list[dict[str, object]]:
    return [
        {
            "component": "Frame type",
            "documented_value": "Availability-defined operational coverage frame",
            "operational_meaning": "Records available to the archived upstream construction process and mappable to the common event ontology",
            "audit_status": "Documented",
            "claim_boundary": "Not a probability sample and not a census of global OSS repositories or developers",
        },
        {
            "component": "Observation window",
            "documented_value": "March 2020-May 2026",
            "operational_meaning": "Time boundary of included source records",
            "audit_status": "Documented",
            "claim_boundary": "Coverage before and after the window is outside the study frame",
        },
        {
            "component": "Source families",
            "documented_value": "Repository; issue; merge request; release; CI; governance document; label/taxonomy; project event; OSS Compass; CANN-related ecosystem records",
            "operational_meaning": "Heterogeneous evidence families mapped into one event schema",
            "audit_status": "Documented",
            "claim_boundary": "Source-family availability differs and does not imply equivalent observability",
        },
        {
            "component": "Event-family composition",
            "documented_value": "MR 54.45%; issue 36.13%; OSS Compass 5.12%; project-event 3.14%; all other families <1.2% combined",
            "operational_meaning": "Observed composition of the 612,528-event ontology",
            "audit_status": "Documented in author fact source",
            "claim_boundary": "Event share measures trace density, not construct importance",
        },
        {
            "component": "Projects/analytical scopes",
            "documented_value": "1,797 upstream project-or-scope identifiers",
            "operational_meaning": "Heterogeneous project or study-defined scope labels retained after upstream harmonization",
            "audit_status": "Aggregate count preserved; project-level manifest not archived",
            "claim_boundary": "Must not be interpreted as 1,797 unique repositories or independent replications",
        },
        {
            "component": "Study-defined CANN scopes",
            "documented_value": "CANN hub; AI4SE-CANN; EI-CANN",
            "operational_meaning": "Contextual cross-project groupings used for F4-F6 bridge evidence",
            "audit_status": "Definitions preserved; source-by-scope counts unavailable",
            "claim_boundary": "Not standardized benchmark datasets or probability-sampling strata",
        },
        {
            "component": "Identity construction",
            "documented_value": "957,012 raw identity records -> 32,567 canonical identities",
            "operational_meaning": "Username, platform ID, available e-mail, organization, co-occurrence, and bot-pattern linkage",
            "audit_status": "Aggregate flow and developer substrate preserved",
            "claim_boundary": "No new gold-standard identity audit; false merges and splits remain possible",
        },
        {
            "component": "Actor-level analytical frame",
            "documented_value": "13,501 developers with attributed events",
            "operational_meaning": "Canonical developers receiving at least one actor-attributed governance event",
            "audit_status": "Fully reproduced in frozen developer output",
            "claim_boundary": "Developers can occur in multiple projects; observations are not project-independent",
        },
        {
            "component": "Unattributed events",
            "documented_value": "91,438 object-level events",
            "operational_meaning": "Retained for context, coverage, and evidence-gap assessment but barred from actor-level functional scores",
            "audit_status": "Aggregate count preserved",
            "claim_boundary": "Unattributed context cannot be converted into individual contribution",
        },
        {
            "component": "Upstream selection audit",
            "documented_value": "Candidate-project, exclusion-reason, mirror/fork, and source-by-scope counts unavailable",
            "operational_meaning": "The current archive begins after upstream source assembly",
            "audit_status": "Not reconstructible from the preserved package",
            "claim_boundary": "The article reports an availability-defined frame and does not claim a reproducible source-universe sampling funnel",
        },
    ]


def regression_references() -> tuple[dict[str, bytes], dict[str, object]]:
    """Read the six prior CSVs for comparison only, never for calculations."""
    manifest_path = REFERENCE_DIR / "reviewer_issue_closure_manifest.json"
    recorded = json.loads(manifest_path.read_text(encoding="utf-8-sig"))
    if set(recorded["outputs"]) != set(OUTPUT_NAMES):
        raise RuntimeError("Expected exactly six prior diagnostic output references")
    references = {}
    for name in OUTPUT_NAMES:
        data = (REFERENCE_DIR / name).read_bytes()
        table = list(csv.reader(io.StringIO(data.decode("utf-8-sig"), newline="")))
        expected = recorded["outputs"][name]
        if digest(data) != expected["sha256"] or len(table) - 1 != expected["rows"]:
            raise RuntimeError(f"Historical regression-reference manifest mismatch: {name}")
        references[name] = data
    return references, {
        "path": str(manifest_path.relative_to(ROOT)),
        "sha256": sha256(manifest_path),
        "role": "Historical output integrity and regression reference only; not analytical input",
    }


def compare_regression(output_dir: Path, references: dict[str, bytes]) -> dict[str, object]:
    checks = {}
    for name, before in references.items():
        after = (output_dir / name).read_bytes()
        previous = list(csv.reader(io.StringIO(before.decode("utf-8-sig"), newline="")))
        current = list(csv.reader(io.StringIO(after.decode("utf-8-sig"), newline="")))
        checks[name] = {
            "rows": len(current) - 1,
            "columns": len(current[0]),
            "data_cells_compared": sum(len(row) for row in current[1:]),
            "headers_and_all_cell_values_identical": current == previous,
            "byte_identical": after == before,
            "before_sha256": digest(before),
            "after_sha256": digest(after),
        }
    return {
        "reference_role": "Existing six CSV outputs; regression comparison only, never analytical input",
        "reference_directory": str(REFERENCE_DIR.relative_to(ROOT)),
        "table_count": len(checks),
        "all_existing_table_values_identical": all(
            check["headers_and_all_cell_values_identical"] for check in checks.values()
        ),
        "all_existing_tables_byte_identical": all(check["byte_identical"] for check in checks.values()),
        "tables": checks,
    }


def main(output_dir: Path = OUT) -> None:
    global _ARCHIVE
    output_dir = Path(output_dir).resolve()
    if any(output_dir.is_relative_to((ROOT / name).resolve()) for name in ("data", "expected", "specification", "src", "tests")):
        raise ValueError("Released inputs, references and code are read-only; choose a separate output directory")
    references, reference_manifest = regression_references()
    _ARCHIVE = CompleteArchive()
    archive = archive_inputs()
    for name in LOGICAL_INPUTS:
        archive.read(name)
    archive.validation["all_seven_diagnostic_inputs_match_release_manifest"] = True
    for name in (OLD_FREEZE, REVISED_FREEZE):
        archive.sources[name]["role"] = "Released frozen documentary provenance; calculation constants unchanged"
    archive.sources[PROXY_OOF]["role"] = "Preserved developer fold assignments and outcomes only; source predictions excluded"
    rows = read_csv(DATA)
    if len(rows) != 13501:
        raise RuntimeError(f"Expected 13,501 developer rows, found {len(rows)}")

    outputs: dict[str, list[dict[str, object]]] = {
        "threshold_sensitivity_extended.csv": threshold_sensitivity(rows),
        "architecture_ablation_study_frame.csv": study_frame_architecture(rows),
        "architecture_ablation_holdout.csv": architecture_holdout(rows),
        "architecture_ablation_proxy.csv": proxy_ablation(rows),
        "threshold_provenance.csv": provenance_rows(),
        "sampling_frame_audit.csv": sampling_frame_rows(),
    }
    for name, table in outputs.items():
        write_csv(output_dir / name, table)

    regression = compare_regression(output_dir, references)
    archive.validation["released_input_files_unchanged_after_run"] = archive.verify_unchanged()

    manifest = {
        "analysis_status": "post-validation diagnostic; no specification changes",
        "seed": SEED,
        "inputs": archive.sources,
        "provenance": archive.provenance(),
        "historical_reference_manifest": reference_manifest,
        "regression": regression,
        "runtime": {"python": platform.python_version(), "numpy": np.__version__},
        "script_sha256": sha256(Path(__file__)),
        "output_directory": str(output_dir.relative_to(ROOT)) if output_dir.is_relative_to(ROOT) else output_dir.name,
        "outputs": {
            name: {"sha256": sha256(output_dir / name), "rows": len(table)}
            for name, table in outputs.items()
        },
        "boundaries": [
            "No Phase 2 revealed-output judgment is used in the architecture ablation.",
            "No threshold is selected or changed from these diagnostics.",
            "Function-specific liberal threshold variants cannot be reconstructed from the aggregate developer substrate.",
            "The preserved archive does not contain a project-level source-universe selection manifest.",
            "Only this existing diagnostic was recalculated; the primary full-population rerun and upstream event or identity construction were not executed.",
            "The existing P1-P6 logistic diagnostics were refitted using unchanged algorithms and archived folds; no new model, observation, or threshold was selected.",
            "Package and content hashes establish released input integrity, not upstream event-to-proxy reconstruction or independent construct validity.",
        ],
    }
    manifest_path = output_dir / "reviewer_issue_closure_manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    if not regression["all_existing_table_values_identical"]:
        raise RuntimeError(f"Diagnostic table regression differs; inspect {manifest_path}")
    print(json.dumps({name: len(table) for name, table in outputs.items()}, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output-dir", type=Path, default=OUT,
        help="Output directory; defaults to outputs/diagnostics inside this package.",
    )
    main(parser.parse_args().output_dir)

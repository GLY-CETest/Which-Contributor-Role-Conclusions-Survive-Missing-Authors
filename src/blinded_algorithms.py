"""Original blinded-metric function bodies with portable in-memory input binding.

No Phase 2 judgments are used. Expected output files are not analytical inputs.
The compatibility labels inside these frozen functions are retained for regression;
"Any overlap or joint stopping state" counts nonempty overlap OR both sets empty
and does not imply agreement about evidence status or stopping reasons.
"""

from __future__ import annotations

import math
from types import FunctionType, SimpleNamespace


def wilson(successes: int, total: int, z: float = 1.959963984540054) -> tuple[float, float]:
    if total == 0:
        return math.nan, math.nan
    p = successes / total
    denominator = 1.0 + z * z / total
    center = (p + z * z / (2.0 * total)) / denominator
    half = z * math.sqrt(p * (1.0 - p) / total + z * z / (4.0 * total * total)) / denominator
    return center - half, center + half


def fisher_two_sided(a: int, b: int, c: int, d: int) -> float:
    """Two-sided Fisher exact p value using the probability-ordering definition."""

    total = a + b + c + d
    row_one = a + b
    column_one = a + c
    low = max(0, row_one - (total - column_one))
    high = min(row_one, column_one)

    def probability(x: int) -> float:
        return (
            math.comb(column_one, x)
            * math.comb(total - column_one, row_one - x)
            / math.comb(total, row_one)
        )

    observed = probability(a)
    return min(
        1.0,
        sum(
            probability(x)
            for x in range(low, high + 1)
            if probability(x) <= observed + 1e-15
        ),
    )


def function_set(value: str) -> set[str]:
    return {
        token.strip()
        for token in value.replace(";", ",").split(",")
        if token.strip() in {"B", "C", "D", "E", "F"}
    }


def expert_primary(value: str) -> str:
    value = value.strip()
    return value[0] if value and value[0] in "BCDEF" else ""


def add_proportion(
    rows: list[dict[str, object]],
    group: str,
    reviewer: str,
    metric: str,
    successes: int,
    total: int,
    notes: str = "",
) -> None:
    low, high = wilson(successes, total)
    rows.append(
        {
            "group": group,
            "reviewer": reviewer,
            "metric": metric,
            "count": successes,
            "n": total,
            "estimate": successes / total,
            "ci_low": low,
            "ci_high": high,
            "notes": notes,
        }
    )


def blinded_metrics() -> list[dict[str, object]]:
    phase = {row["case_id"]: row for row in read_csv(PHASE1_CASES)}
    specs = {row["case_id"]: row for row in read_csv(HOLDOUT_SPEC)}
    if set(phase) != set(specs) or len(phase) != 72:
        raise ValueError("Locked Phase 1 and holdout specification must contain the same 72 cases")

    rows: list[dict[str, object]] = []
    for reviewer in ("A", "B"):
        gate_counts = {
            "above": {"qualified": 0, "unqualified": 0, "function": 0, "n": 0},
            "below": {"qualified": 0, "unqualified": 0, "function": 0, "n": 0},
        }
        primary_exact = 0
        exact_set = 0
        overlap_or_joint_stop = 0
        system_contained_all = 0
        system_contained_nonempty = 0
        system_nonempty = 0
        true_positive = 0
        system_positive = 0
        expert_positive = 0

        for case_id, case in phase.items():
            spec = specs[case_id]
            system = function_set(case["spec_set"])
            expert = function_set(case[f"{reviewer}_set"])
            spec_primary = case["spec_primary"].strip()
            review_primary = expert_primary(case[f"{reviewer}_primary"])
            gate = (
                "below"
                if spec["functional_profile_status_ebce_ft"].strip()
                == "insufficient evidence"
                else "above"
            )
            qualified = case[f"{reviewer}_suff"].strip().lower() in {
                "sufficient",
                "partially sufficient",
            }

            gate_counts[gate]["n"] += 1
            gate_counts[gate]["qualified" if qualified else "unqualified"] += 1
            gate_counts[gate]["function"] += bool(expert)
            primary_exact += spec_primary == review_primary
            exact_set += system == expert
            overlap_or_joint_stop += (not system and not expert) or bool(system & expert)
            system_contained_all += system <= expert
            if system:
                system_nonempty += 1
                system_contained_nonempty += system <= expert
            true_positive += len(system & expert)
            system_positive += len(system)
            expert_positive += len(expert)

        add_proportion(rows, "gate", reviewer, "Qualified above gate", gate_counts["above"]["qualified"], gate_counts["above"]["n"])
        add_proportion(rows, "gate", reviewer, "Qualified below gate", gate_counts["below"]["qualified"], gate_counts["below"]["n"])
        add_proportion(rows, "gate", reviewer, "Function assigned above gate", gate_counts["above"]["function"], gate_counts["above"]["n"])
        add_proportion(rows, "gate", reviewer, "Function assigned below gate", gate_counts["below"]["function"], gate_counts["below"]["n"])
        gate_agreement = gate_counts["above"]["qualified"] + gate_counts["below"]["unqualified"]
        add_proportion(rows, "gate", reviewer, "Gate-status agreement", gate_agreement, 72)
        fisher_p = fisher_two_sided(
            gate_counts["above"]["qualified"],
            gate_counts["above"]["unqualified"],
            gate_counts["below"]["qualified"],
            gate_counts["below"]["unqualified"],
        )
        rows.append(
            {
                "group": "gate",
                "reviewer": reviewer,
                "metric": "Fisher exact p value",
                "count": "",
                "n": 72,
                "estimate": fisher_p,
                "ci_low": "",
                "ci_high": "",
                "notes": "Qualified versus unqualified by gate status; two-sided",
            }
        )

        add_proportion(rows, "system-human", reviewer, "Primary exact agreement", primary_exact, 72)
        add_proportion(rows, "system-human", reviewer, "Exact function-set match", exact_set, 72)
        add_proportion(rows, "system-human", reviewer, "Any overlap or joint stopping state", overlap_or_joint_stop, 72)
        add_proportion(rows, "system-human", reviewer, "System-set containment overall", system_contained_all, 72, "Empty system sets count as contained")
        add_proportion(rows, "system-human", reviewer, "System-set containment among functional outputs", system_contained_nonempty, system_nonempty)
        add_proportion(rows, "system-human", reviewer, "Micro precision", true_positive, system_positive)
        add_proportion(rows, "system-human", reviewer, "Micro recall", true_positive, expert_positive)

    return rows

def bind_inputs(phase_rows, holdout_rows):
    """Bind independent copies of the frozen functions to the supplied coded rows."""
    loaded = {"phase1": phase_rows, "holdout": holdout_rows}
    namespace = {
        "math": math,
        "PHASE1_CASES": "phase1",
        "HOLDOUT_SPEC": "holdout",
        "read_csv": lambda key: loaded[key],
    }
    for name in ("wilson", "fisher_two_sided", "function_set", "expert_primary",
                 "add_proportion", "blinded_metrics"):
        original = globals()[name]
        namespace[name] = FunctionType(original.__code__, namespace, name, original.__defaults__)
    return SimpleNamespace(**namespace)

"""Unchanged frozen computation functions; see docs/PROVENANCE.md for the adapted input transport."""
from __future__ import annotations

import argparse

import csv

import hashlib

import json

import math

import os

from collections import Counter, defaultdict

from datetime import datetime, timezone

from pathlib import Path

from typing import Any, Iterable

FREEZE_ID = "EBCE-OSG-FT-20260728"

DIM_ORDER = ["B", "C", "D", "E", "F"]

DIM_LABELS = {
    "B": "Issue responder",
    "C": "Procedural gatekeeper",
    "D": "Delivery closer",
    "E": "Institutional maintainer",
    "F": "Ecosystem bridge",
}

NEW_FIELDS = [
    "general_evidence_gate_ebce_ft",
    "formal_evidence_condition_gate_ebce_ft",
    "CONF_recomputed_ebce_ft",
    "FunctionalGCS_ebce_ft",
    "AdjFunctionalGCS_ebce_ft",
    "FunctionalGCS_formal_report_ebce_ft",
    "AdjFunctionalGCS_formal_report_ebce_ft",
    "B_gate_frozen_ebce_ft",
    "C_gate_frozen_ebce_ft",
    "D_gate_frozen_ebce_ft",
    "E_gate_frozen_ebce_ft",
    "F_gate_frozen_ebce_ft",
    "eligible_function_dimensions_ebce_ft",
    "functional_membership_dimensions_ebce_ft",
    "primary_function_dimension_ebce_ft",
    "functional_profile_ebce_ft",
    "functional_profile_status_ebce_ft",
    "functional_profile_margin_ebce_ft",
    "PersistenceScore_ebce_ft",
    "temporal_evidence_gate_ebce_ft",
    "persistence_reportability_status_ebce_ft",
    "persistence_reportability_reason_ebce_ft",
    "PersistenceScore_reported_ebce_ft",
]

def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()

def as_float(v: Any, default: float = 0.0) -> float:
    if v is None or str(v).strip() == "":
        return default
    return float(v)

def as_int(v: Any, default: int = 0) -> int:
    if v is None or str(v).strip() == "":
        return default
    return int(float(v))

def as_bool_bot(v: Any) -> bool:
    return str(v).strip().lower() in {"yes", "true", "1", "bot"}

def fmt(x: float | None) -> str:
    if x is None:
        return ""
    if abs(x) < 5e-18:
        x = 0.0
    return format(float(x), ".17g")

def recompute_conf(row: dict[str, str]) -> float:
    h1 = as_float(row["H1_evidence_coverage"])
    h2 = as_float(row["H2_cross_source_consistency"])
    h3 = as_float(row["H3_critical_gap_rate"])
    h4 = as_float(row["H4_contextual_fit"])
    h5 = as_float(row["H5_identity_resolution_reliability"])
    product = h1 * h2 * max(0.0, 1.0 - h3) * h4 * h5
    return product ** (1.0 / 5.0) if product > 0 else 0.0

def compute_row(row: dict[str, str], spec: dict[str, Any]) -> dict[str, str]:
    is_bot = as_bool_bot(row["bot_flag"])
    g = spec["general_evidence_gate"]
    conf_floor = float(spec["formal_evidence_condition_gate"]["CONF_floor"])
    profile_floor = 0.30
    mixed_delta = 0.07

    general = (
        as_float(row["total_events"]) >= g["min_total_events"]
        and as_float(row["complete_events"]) >= g["min_complete_events"]
        and as_float(row["distinct_event_dates"]) >= g["min_distinct_event_dates"]
        and as_float(row["H5_identity_resolution_reliability"]) >= g["min_identity_reliability_H5"]
        and (not g["exclude_bots_from_human_interpretation"] or not is_bot)
    )
    conf = recompute_conf(row)
    formal = general and conf >= conf_floor

    # The archived B-F gate fields are the authoritative frozen outputs of the
    # upstream evidence-chain audit. The visible count fields provide necessary
    # but not sufficient conditions because the gate also preserves upstream
    # semantic/completeness decisions not reconstructable from these aggregates.
    gates = {d: as_int(row[f"{d}_gate"]) == 1 for d in DIM_ORDER}

    dim_scores = {d: as_float(row[f"{d}_score_v2"]) for d in DIM_ORDER}
    functional_gcs = sum(dim_scores.values()) / len(DIM_ORDER)
    adj_functional_gcs = functional_gcs * conf

    eligible = [d for d in DIM_ORDER if formal and gates[d] and dim_scores[d] >= profile_floor]
    membership: list[str] = []
    primary = ""
    margin: float | None = None

    if is_bot:
        functional_status = "automation/bot actor"
        functional_profile = "Automation/bot actor"
    elif not formal:
        functional_status = "insufficient evidence"
        functional_profile = "Insufficient evidence"
    elif not eligible:
        functional_status = "functionally unclassified"
        functional_profile = "Functionally unclassified"
    else:
        # Highest eligible score, with deterministic B,C,D,E,F tie order.
        primary = max(eligible, key=lambda d: (dim_scores[d], -DIM_ORDER.index(d)))
        top = dim_scores[primary]
        membership = [d for d in eligible if top - dim_scores[d] <= mixed_delta + 1e-15]
        if len(membership) == 1:
            functional_status = "single functional interpretation"
            functional_profile = DIM_LABELS[primary]
        else:
            functional_status = "mixed functional interpretation"
            functional_profile = "Mixed: " + " + ".join(DIM_LABELS[d] for d in membership)
        vals = sorted((dim_scores[d] for d in eligible), reverse=True)
        if len(vals) > 1:
            margin = vals[0] - vals[1]

    temporal_gate = (
        as_float(row["active_months"]) >= 3
        and as_float(row["presence_span_days"]) >= 60
        and as_float(row["total_events"]) >= 5
    )
    persistence_score = as_float(row["A_score_v2"])
    if is_bot:
        persistence_status = "not applicable: automation/bot"
        persistence_reason = "automation/bot actor"
        persistence_report = None
    elif not formal:
        # The frozen four-status taxonomy uses this status for any developer who
        # has not reached formal interpretability. The separate reason field
        # preserves whether failure occurred at the general gate or CONF floor.
        persistence_status = "insufficient general evidence"
        if not general:
            persistence_reason = "general evidence gate not passed"
        else:
            persistence_reason = "formal evidence-condition gate not passed"
        persistence_report = None
    elif not temporal_gate:
        persistence_status = "insufficient temporal evidence"
        persistence_reason = "temporal evidence gate not passed"
        persistence_report = None
    else:
        persistence_status = "reportable temporal persistence"
        persistence_reason = "general, formal, and temporal gates passed"
        persistence_report = persistence_score

    return {
        "general_evidence_gate_ebce_ft": "1" if general else "0",
        "formal_evidence_condition_gate_ebce_ft": "1" if formal else "0",
        "CONF_recomputed_ebce_ft": fmt(conf),
        "FunctionalGCS_ebce_ft": fmt(functional_gcs),
        "AdjFunctionalGCS_ebce_ft": fmt(adj_functional_gcs),
        "FunctionalGCS_formal_report_ebce_ft": fmt(functional_gcs) if formal else "",
        "AdjFunctionalGCS_formal_report_ebce_ft": fmt(adj_functional_gcs) if formal else "",
        "B_gate_frozen_ebce_ft": "1" if gates["B"] else "0",
        "C_gate_frozen_ebce_ft": "1" if gates["C"] else "0",
        "D_gate_frozen_ebce_ft": "1" if gates["D"] else "0",
        "E_gate_frozen_ebce_ft": "1" if gates["E"] else "0",
        "F_gate_frozen_ebce_ft": "1" if gates["F"] else "0",
        "eligible_function_dimensions_ebce_ft": ";".join(eligible),
        "functional_membership_dimensions_ebce_ft": ";".join(membership),
        "primary_function_dimension_ebce_ft": primary,
        "functional_profile_ebce_ft": functional_profile,
        "functional_profile_status_ebce_ft": functional_status,
        "functional_profile_margin_ebce_ft": fmt(margin),
        "PersistenceScore_ebce_ft": fmt(persistence_score),
        "temporal_evidence_gate_ebce_ft": "1" if temporal_gate else "0",
        "persistence_reportability_status_ebce_ft": persistence_status,
        "persistence_reportability_reason_ebce_ft": persistence_reason,
        "PersistenceScore_reported_ebce_ft": fmt(persistence_report),
    }

def quantile(values: list[float], q: float) -> float | None:
    if not values:
        return None
    x = sorted(values)
    if len(x) == 1:
        return x[0]
    pos = (len(x) - 1) * q
    lo = int(math.floor(pos)); hi = int(math.ceil(pos))
    if lo == hi:
        return x[lo]
    return x[lo] + (x[hi] - x[lo]) * (pos - lo)

def summary_stats(values: Iterable[float]) -> dict[str, Any]:
    vals = list(values)
    if not vals:
        return {"n": 0, "mean": None, "median": None, "p25": None, "p75": None, "min": None, "max": None}
    return {
        "n": len(vals),
        "mean": sum(vals) / len(vals),
        "median": quantile(vals, 0.5),
        "p25": quantile(vals, 0.25),
        "p75": quantile(vals, 0.75),
        "min": min(vals),
        "max": max(vals),
    }

def write_table(path: Path, headers: list[str], rows: Iterable[Iterable[Any]]) -> None:
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(headers)
        for row in rows:
            w.writerow(row)

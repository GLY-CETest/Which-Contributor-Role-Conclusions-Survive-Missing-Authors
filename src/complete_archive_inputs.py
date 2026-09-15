"""Package-local, checksum-verified inputs for the portable analysis scripts.

The compatibility class name is historical. It does not open the author archive
or the original reviewer workbooks. See docs/PROVENANCE.md.
"""
from __future__ import annotations

import csv
import hashlib
import importlib
import io
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = ROOT / "data"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def parse_csv(data):
    return list(csv.DictReader(io.StringIO(data.decode("utf-8-sig"), newline="")))


class CompleteArchive:
    def __init__(self):
        self.manifest_path = ROOT / "data/INPUT_MANIFEST.json"
        self.manifest_bytes = self.manifest_path.read_bytes()
        self.entries = json.loads(self.manifest_bytes)["logical_inputs"]
        self.sources = {}
        self.cache = {}
        self.validation = {}

    def read(self, name):
        entry = self.entries[name]
        path = (ROOT / entry["path"]).resolve()
        if not path.is_relative_to(ROOT):
            raise ValueError("Input manifest points outside this package")
        data = path.read_bytes()
        if digest(data) != entry["sha256"]:
            raise ValueError(f"Package input checksum mismatch: {entry['path']}")
        self.sources[name] = {"path": entry["path"], "sha256": entry["sha256"],
                              "role": "Package-local derived input or explicit regression reference"}
        self.cache[name] = data
        return data

    def csv(self, name):
        rows = parse_csv(self.read(name))
        entry = self.entries[name]
        if "rows" in entry and len(rows) != entry["rows"]:
            raise ValueError(f"Unexpected row count: {name}")
        if "fields" in entry and (not rows or list(rows[0]) != entry["fields"]):
            raise ValueError(f"Unexpected schema: {name}")
        return rows

    def json(self, name):
        return json.loads(self.read(name).decode("utf-8-sig"))

    def core(self):
        self.read("core_implementation")
        return importlib.import_module("frozen_core")

    def frozen_inputs(self):
        spec = self.json("specification")
        substrate = self.csv("substrate")
        expected = self.csv("official_output")
        if len(substrate) != 13501 or len(expected) != 13501:
            raise ValueError("Expected all 13,501 retained developers")
        by_id = {r["canonical_developer_id"]: r for r in substrate}
        if len(by_id) != 13501 or len({r["canonical_developer_id"] for r in expected}) != 13501:
            raise ValueError("Duplicate developer key")
        core = self.core()
        verified_rows = []
        rounding_differences = 0
        for ref in expected:
            row = by_id[ref["canonical_developer_id"]]
            if any(ref[k] != v for k, v in row.items()):
                raise ValueError("Expected output does not preserve input values")
            result = core.compute_row(row, spec)
            for k, v in result.items():
                if ref[k] == v:
                    continue
                # Cross-platform libm rounding in the geometric mean can differ
                # by one binary64 ULP. Categorical decisions must match exactly.
                try:
                    matches = math.isclose(float(ref[k]), float(v), rel_tol=0, abs_tol=1e-15)
                except ValueError:
                    matches = False
                if not matches:
                    raise ValueError(f"Frozen decision recomputation differs: {k}")
                rounding_differences += 1
            verified_rows.append(ref)
        self.validation.update(all_13501_frozen_decisions_recomputed=True,
                               all_23_output_fields_within_1e_15=True,
                               numerical_serialization_differences=rounding_differences,
                               original_upstream_scores_and_semantic_gates_reconstructed=False)
        # Preserve original stored float strings for downstream regression.
        return spec, by_id, verified_rows

    def phase1_vectors(self):
        phase = self.csv("phase1_cases")
        lock = self.json("phase1_lock")
        cases = {r["case_id"] for r in phase}
        expected_cases = {r["case_id"] for r in self.csv("holdout_specification")}
        if len(phase) != 72 or len(cases) != 72 or cases != expected_cases:
            raise ValueError("Valid Phase 1 coded case coverage mismatch")
        for row in phase:
            for reviewer in "AB":
                if not set(filter(None, row[f"{reviewer}_set"].split(";"))) <= set("BCDEF"):
                    raise ValueError("Unexpected functional label")
                if row[f"{reviewer}_suff"] not in {"Sufficient", "Partially sufficient", "Insufficient"}:
                    raise ValueError("Unexpected sufficiency category")
                if float(row[f"{reviewer}_persistence_rating"]) not in {1, 2, 3, 4, 5}:
                    raise ValueError("Unexpected persistence rating")
        checks = {"expert_" + r: {"matched_cases": 72,
                    "coded_vector_sha256": self.entries["phase1_cases"]["sha256"],
                    "original_workbook_checked_at_build_time_only": True,
                    "original_workbook_checked_in_this_run": False} for r in "AB"}
        self.validation["public_coded_vectors_verified"] = True
        return phase, lock, checks

    def verify_unchanged(self):
        if self.manifest_path.read_bytes() != self.manifest_bytes:
            raise ValueError("Input manifest changed during execution")
        for name, before in self.cache.items():
            if self.read(name) != before:
                raise ValueError("Input changed during execution")
        return True

    def provenance(self):
        return {"authority": "Derived package from the designated July 30 archive, plus explicitly dated post-hoc code",
                "runtime_source": "Only package-local files; no private archive or network access",
                "input_manifest_sha256": digest(self.manifest_bytes),
                "sources": self.sources, "validation": self.validation,
                "boundary": "File integrity and downstream repeatability do not validate upstream attribution, reviewer independence, or release permission."}


def existing_validation_algorithms(phase_rows, holdout_rows):
    import blinded_algorithms
    source = ROOT / "src/blinded_algorithms.py"
    return blinded_algorithms.bind_inputs(phase_rows, holdout_rows), {"path": "src/blinded_algorithms.py", "sha256": digest(source.read_bytes()),
                               "usage": "Preserved metric algorithms with package-local coded vectors"}


def prior_tables(output_dir, prefix):
    return {p.name: {"bytes": p.read_bytes(), "rows": parse_csv(p.read_bytes())}
            for p in (ROOT / "expected/diagnostics").glob(prefix + "_*.csv")}


def verify_tables_unchanged(output_dir, previous):
    checks = {}
    for name, prior in previous.items():
        data = (output_dir / name).read_bytes()
        if parse_csv(data) != prior["rows"]:
            raise ValueError(f"Diagnostic regression differs: {name}")
        checks[name] = {"rows": len(prior["rows"]), "all_cell_values_identical": True,
                        "byte_identical": data == prior["bytes"]}
    return {"existing_table_count": len(checks), "all_existing_table_values_identical": True, "tables": checks}

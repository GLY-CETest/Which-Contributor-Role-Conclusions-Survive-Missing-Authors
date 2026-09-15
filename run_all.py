"""Run the self-contained downstream reproduction and regression checks."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import platform
import re
import subprocess
import sys
import time
from pathlib import Path

import numpy as np

from verify_release import verify

ROOT = Path(__file__).resolve().parent


def csv_rows(path):
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.reader(handle))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--with-figures", action="store_true", help="Also run the optional Matplotlib plots")
    args = parser.parse_args()
    if not __debug__:
        raise RuntimeError("Do not use Python -O: retained validation assertions must be enabled")
    start = time.perf_counter()
    inventory = verify()
    sys.path.insert(0, str(ROOT / "src"))
    from complete_archive_inputs import CompleteArchive
    archive = CompleteArchive()
    for name in archive.entries:
        archive.read(name)
    archive.frozen_inputs()
    archive.phase1_vectors()
    jobs = [
        ["-m", "unittest", "discover", "-s", "tests", "-v"],
        ["src/reproduce_summaries.py"],
        ["src/complete_reviewer_diagnostics.py"],
        ["src/deep_review_metrics_diagnostics.py"],
        ["src/deep_review_selection_diagnostics.py"],
    ]
    if args.with_figures:
        jobs.append(["plotting/run_figures.py"])
    environment = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", PYTHONUTF8="1", MPLBACKEND="Agg")
    completed = []
    for job in jobs:
        label = " ".join(job)
        print(f"Running: {label}", flush=True)
        result = subprocess.run([sys.executable, "-B", *job], cwd=ROOT, env=environment,
                                text=True, encoding="utf-8", capture_output=True)
        if result.returncode:
            # Print for troubleshooting but do not distribute machine paths in a log.
            print((result.stdout + result.stderr).replace(str(ROOT), "[package]"), file=sys.stderr)
            raise RuntimeError(f"Reproduction failed: {label}")
        entry = {"entry_point": label, "exit_code": 0}
        if job[0] == "-m":
            count = re.search(r"Ran (\d+) tests?", result.stderr)
            if not count:
                raise RuntimeError("Unit-test completion count is missing")
            entry["tests_passed"] = int(count.group(1))
        completed.append(entry)
    comparisons = {}
    for expected in sorted((ROOT / "expected/diagnostics").glob("*.csv")):
        actual = ROOT / "outputs/diagnostics" / expected.name
        before, after = csv_rows(expected), csv_rows(actual)
        if before != after:
            raise RuntimeError(f"Diagnostic regression differs: {expected.name}")
        comparisons[expected.name] = {"rows": len(after) - 1, "columns": len(after[0]),
            "all_cells_identical": True,
            "byte_identical": expected.read_bytes() == actual.read_bytes(),
            "sha256": hashlib.sha256(actual.read_bytes()).hexdigest()}
    if len(comparisons) != 20:
        raise RuntimeError("Expected exactly 20 diagnostic tables")
    archive.verify_unchanged()
    report = {"status": "PASS", "scope": "Frozen-input downstream reproduction, not raw-source reconstruction",
              "software": {"python": platform.python_version(), "numpy": np.__version__},
              "elapsed_seconds": round(time.perf_counter() - start, 3),
              "inventory": inventory, "input_checks": archive.validation,
              "completed": completed, "diagnostic_tables": comparisons,
              "diagnostic_table_count": len(comparisons),
              "diagnostic_data_cells": sum(v["rows"] * v["columns"] for v in comparisons.values()),
              "with_figures": args.with_figures,
              "source_access": "Package-local files only; no original workbook or private archive path is configured"}
    out = ROOT / "outputs"
    out.mkdir(exist_ok=True)
    (out / "run_report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: report[k] for k in ("status", "elapsed_seconds", "diagnostic_table_count", "diagnostic_data_cells", "with_figures")}, indent=2))


if __name__ == "__main__":
    main()

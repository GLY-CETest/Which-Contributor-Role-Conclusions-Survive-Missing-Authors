"""Redraw manuscript Figures 3--7 and supplementary Figures S1--S2 offline.

The default input is the supplied frozen plot-table snapshot. This command is
plot reproduction, not evidence that upstream source collection was rerun.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[1]
PLOTTING = ROOT / "plotting"
INPUTS = ROOT / "expected" / "figures"


def verify_inputs() -> dict[str, dict[str, object]]:
    manifest = json.loads((PLOTTING / "plot_data_manifest.json").read_text(encoding="utf-8"))
    observations = {}
    for name, expected in manifest["files"].items():
        path = INPUTS / name
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        if digest != expected["sha256"]:
            raise ValueError(f"Plot input checksum mismatch: {name}")
        with path.open(encoding="utf-8-sig", newline="") as handle:
            reader = csv.DictReader(handle)
            fields = reader.fieldnames
            rows = list(reader)
        if fields != expected["columns"] or len(rows) != expected["rows"]:
            raise ValueError(f"Plot input schema/row-count mismatch: {name}")
        observations[name] = {"sha256": digest, "rows": len(rows), "columns": fields}
    return observations


def verify_round_trip(output_dir: Path) -> dict[str, int]:
    """Check all six exported main-figure tables cell for cell after redraw."""
    report = {}
    for path in sorted(INPUTS.glob("figure*.csv")):
        with path.open(encoding="utf-8-sig", newline="") as handle:
            expected = list(csv.DictReader(handle))
        result_path = output_dir / "plotted_data" / path.name
        with result_path.open(encoding="utf-8-sig", newline="") as handle:
            observed = list(csv.DictReader(handle))
        if expected != observed:
            raise ValueError(f"Plot-data round-trip mismatch: {path.name}")
        report[path.name] = len(expected)
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=ROOT / "outputs" / "figures")
    parser.add_argument("--verify-only", action="store_true")
    args = parser.parse_args()
    observations = verify_inputs()
    if args.verify_only:
        print(f"PASS: {len(observations)} frozen plot tables verified.")
        return
    output_dir = args.output_dir.resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ)
    env["MPLBACKEND"] = "Agg"
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["PYTHONUTF8"] = "1"
    artifacts = []
    for number in ["3", "4", "5", "6", "7", "S1", "S2"]:
        script = PLOTTING / f"figure{number}" / f"plot_figure{number}.py"
        command = [sys.executable, "-B", str(script), "--output-dir", str(output_dir),
                   "--preview-dir", str(output_dir)]
        if number.isdigit():
            command += ["--data-dir", str(output_dir / "plotted_data")]
        subprocess.run(command, check=True, cwd=ROOT, env=env)
        stem = f"figure{number}_ipm" if number.isdigit() else f"figureE{number[-1]}"
        for extension in ("pdf", "png"):
            name = f"{stem}.{extension}"
            if not (output_dir / name).is_file():
                raise RuntimeError(f"Expected figure was not generated: {name}")
            artifacts.append(name)
    cells = verify_round_trip(output_dir)
    report = {"scope": "Redraw supplied frozen plot tables; no upstream data reconstruction",
              "input_checks": observations, "round_trip_rows": cells, "artifacts": artifacts}
    (output_dir / "plot_verification.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"PASS: {len(artifacts)} image files; six main-figure data tables unchanged.")


if __name__ == "__main__":
    main()

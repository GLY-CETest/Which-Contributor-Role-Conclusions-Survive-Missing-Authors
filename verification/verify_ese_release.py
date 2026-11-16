#!/usr/bin/env python3
"""Verify the accompanying ESE snapshot and its document links.

This checks distributed bytes and navigation, not raw-graph execution,
historical authorship, public availability, or mathematical proof validity.
"""
from pathlib import Path
import argparse
import hashlib
import json
import re
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, default=ROOT / "ESE_RELEASE_MANIFEST.json")
    args = parser.parse_args()
    manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
    failures = []
    for name, expected in manifest["files"].items():
        path = (ROOT / name).resolve()
        if ROOT != path and ROOT not in path.parents:
            failures.append(f"Path outside snapshot: {name}")
            continue
        if not path.is_file():
            failures.append(f"Missing file: {name}")
            continue
        data = path.read_bytes()
        if len(data) != expected["bytes"] or hashlib.sha256(data).hexdigest() != expected["sha256"]:
            failures.append(f"Changed file: {name}")

    # The frozen Linux reference verifier compares POSIX paths literally.
    # Check the same fixed file set without changing its pinned implementation.
    reference = ROOT / "additional" / "reference"
    pins = json.loads((reference / "MANIFEST.json").read_text(encoding="utf-8"))["files"]
    expected_paths = {entry["path"] for entry in pins} | {"MANIFEST.json"}
    actual_paths = {path.relative_to(reference).as_posix()
                    for path in reference.rglob("*") if path.is_file()}
    if len(expected_paths) != len(pins) + 1 or actual_paths != expected_paths:
        failures.append("Frozen additional/reference file set differs from its manifest")
    for entry in pins:
        path = reference / entry["path"]
        if not path.is_file():
            continue
        data = path.read_bytes()
        if len(data) != entry["bytes"] or hashlib.sha256(data).hexdigest() != entry["sha256"]:
            failures.append("Frozen reference mismatch: " + entry["path"])

    documents = [ROOT / "README.md", *sorted((ROOT / "docs").rglob("*.md"))]
    links_checked = 0
    for document in documents:
        if not document.is_file():
            failures.append(f"Missing document: {document.relative_to(ROOT)}")
            continue
        text = document.read_text(encoding="utf-8")
        for target in re.findall(r"\[[^\]]*\]\(([^)]+)\)", text):
            target = target.strip().split(' "', 1)[0].strip("<>")
            parsed = urlsplit(target)
            if parsed.scheme or parsed.netloc or not parsed.path:
                continue
            local = (document.parent / unquote(parsed.path)).resolve()
            links_checked += 1
            if ROOT != local and ROOT not in local.parents:
                failures.append(f"External local link: {document.relative_to(ROOT)} -> {target}")
            elif not local.exists():
                failures.append(f"Broken link: {document.relative_to(ROOT)} -> {target}")
    if failures:
        for failure in failures:
            print(failure)
        raise SystemExit(1)
    print(json.dumps({
        "status": "passed",
        "release_id": manifest["release_id"],
        "files_checked": len(manifest["files"]),
        "frozen_reference_files_checked": len(pins),
        "documents_checked": len(documents),
        "local_links_checked": links_checked,
        "scope": "Distributed bytes and local document targets only; no new scientific execution."
    }, indent=2))


if __name__ == "__main__":
    main()

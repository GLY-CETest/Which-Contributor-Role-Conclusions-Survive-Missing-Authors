"""Verify versioned files against RELEASE_MANIFEST.json; no network or writes."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
IGNORED = {"outputs", "__pycache__", ".venv", ".git", ".ipynb_checkpoints"}


def inventory_paths():
    for path in ROOT.rglob("*"):
        relative = path.relative_to(ROOT)
        if path.is_file() and not any(part in IGNORED for part in relative.parts):
            if path.name not in {"RELEASE_MANIFEST.json", ".DS_Store", "Thumbs.db"} and path.suffix != ".pyc":
                yield relative.as_posix()


def verify():
    manifest = json.loads((ROOT / "RELEASE_MANIFEST.json").read_text(encoding="utf-8"))
    files = manifest["files"]
    if set(files) != set(inventory_paths()):
        raise ValueError("Release inventory changed: regenerate the approved inventory after reviewing changes")
    for relative, entry in files.items():
        path = (ROOT / relative).resolve()
        if not path.is_relative_to(ROOT):
            raise ValueError("Invalid relative path in release inventory")
        data = path.read_bytes()
        if len(data) != entry["bytes"] or hashlib.sha256(data).hexdigest() != entry["sha256"]:
            raise ValueError(f"Release checksum mismatch: {relative}")
    return {"versioned_files_verified": len(files), "status": "PASS",
            "boundary": "Integrity check only, not a signature, ethics review, or data-release authorization"}


if __name__ == "__main__":
    print(json.dumps(verify(), indent=2))

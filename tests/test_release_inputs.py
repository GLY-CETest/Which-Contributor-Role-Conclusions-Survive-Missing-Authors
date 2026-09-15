"""Integrity, cross-table and valid-review-vector checks."""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import complete_archive_inputs as inputs


class ReleasedInputs(unittest.TestCase):
    def test_keys_and_labels(self):
        a = inputs.CompleteArchive()
        _, rows, output = a.frozen_inputs()
        phase, _, _ = a.phase1_vectors()
        mapping = a.csv("holdout_map")
        self.assertEqual(len(rows), 13501)
        self.assertEqual(len({r["case_id"] for r in mapping}), 72)
        self.assertEqual(len({r["canonical_developer_id"] for r in mapping}), 72)
        self.assertTrue(all(r["canonical_developer_id"] in rows for r in mapping))
        self.assertEqual({r["case_id"] for r in mapping}, {r["case_id"] for r in phase})
        self.assertTrue(all(set(r).isdisjoint({"canonical_username", "organizations"}) for r in output))
        self.assertTrue(all(k.startswith("D") and len(k) == 17 for k in rows))

    def test_function_judgments_recover_supported_sets(self):
        a = inputs.CompleteArchive()
        judgments = a.csv("phase1_function_judgments")
        keyed = {(r["case_id"], r["reviewer"], r["function"]): r["judgment"] for r in judgments}
        self.assertEqual(len(judgments), 720)
        self.assertEqual(len(keyed), 720)
        for row in a.csv("phase1_cases"):
            for reviewer in "AB":
                supported = {d for d in "BCDEF" if keyed[(row["case_id"], reviewer, d)] == "Supported"}
                self.assertEqual(supported, set(filter(None, row[f"{reviewer}_set"].split(";"))))

    def test_fixed_folds_and_phase2_joins(self):
        a = inputs.CompleteArchive()
        developers = {r["canonical_developer_id"] for r in a.csv("substrate")}
        folds = a.csv("proxy_oof")
        self.assertEqual(len(folds), 13035)
        self.assertEqual(len({(r["target"], r["canonical_developer_id"]) for r in folds}), 13035)
        self.assertTrue(all(r["canonical_developer_id"] in developers for r in folds))
        self.assertEqual({int(r["fold"]) for r in folds}, set(range(10)))
        self.assertEqual({r["case_id"] for r in a.csv("phase1_cases")},
                         {r["case_id"] for r in a.csv("phase2_cases")})

    def test_checksum_failure_and_path_escape_rejected(self):
        # Test on disposable synthetic files, never modify released data.
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "data").mkdir()
            (root / "data/x.csv").write_text("field\n1\n", encoding="utf-8")
            manifest = {"logical_inputs": {"x": {"path": "data/x.csv", "sha256": "0" * 64}}}
            (root / "data/INPUT_MANIFEST.json").write_text(json.dumps(manifest), encoding="utf-8")
            with patch.object(inputs, "ROOT", root):
                with self.assertRaisesRegex(ValueError, "checksum mismatch"):
                    inputs.CompleteArchive().read("x")
                manifest["logical_inputs"]["x"]["path"] = "../outside.csv"
                (root / "data/INPUT_MANIFEST.json").write_text(json.dumps(manifest), encoding="utf-8")
                with self.assertRaisesRegex(ValueError, "outside this package"):
                    inputs.CompleteArchive().read("x")


if __name__ == "__main__":
    unittest.main()

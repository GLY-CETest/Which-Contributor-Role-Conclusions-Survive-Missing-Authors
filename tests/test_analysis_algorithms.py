"""Frozen-algorithm regression signatures and small numerical boundary tests."""

import ast
import hashlib
import math
from pathlib import Path
import sys
import tempfile
import unittest

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import blinded_algorithms as blinded
import complete_reviewer_diagnostics as complete
import deep_review_metrics_diagnostics as metrics
import deep_review_selection_diagnostics as selection
import reproduce_summaries as summaries
from complete_archive_inputs import CompleteArchive


class FrozenAlgorithmSignatures(unittest.TestCase):
    def test_algorithm_function_bodies_unchanged(self):
        # These AST hashes were compared to the author-side source functions
        # during release assembly. Whitespace and transport/report edits are
        # excluded; every listed calculation function is otherwise unchanged.
        signatures = {
            "deep_review_selection_diagnostics": "b35b5aced87b69e80ce9df97d41284c0f0ca653a29664baaeff1a42797b8bfb7",
            "deep_review_metrics_diagnostics": "37314923e91174139105e3360f38d43cacdc35daf14b831e8e8cbeb3041987ad",
            "complete_reviewer_diagnostics": "8c8d373ecc701c26bf6b820a2b62feb57553de1cb4f94b44255ccf8a86683610",
            "blinded_algorithms": "a603c9316d4362efacef9c3b47edf96629b546269b77c675b354be3e340b74e0",
        }
        excluded = {"main", "read_csv", "write_csv", "output_csv", "output_json",
                    "sha256", "archive_inputs", "regression_references",
                    "compare_regression", "bind_inputs"}
        for name, expected in signatures.items():
            with self.subTest(module=name):
                tree = ast.parse((ROOT / "src" / f"{name}.py").read_text(encoding="utf-8-sig"))
                nodes = [node for node in tree.body
                         if isinstance(node, ast.FunctionDef) and node.name not in excluded]
                payload = ast.dump(ast.Module(body=nodes, type_ignores=[]),
                                   include_attributes=False).encode()
                self.assertEqual(hashlib.sha256(payload).hexdigest(), expected)

    def test_analysis_constants_unchanged(self):
        self.assertEqual(metrics.SEED, 20260913)
        self.assertEqual(metrics.REPLICATES, 20000)
        self.assertEqual(complete.SEED, 20260727)
        self.assertEqual(complete.BASE["functional_floor"], .30)
        self.assertEqual(complete.BASE["mixed_delta"], .07)
        self.assertEqual(complete.BASE["conf_floor"], .40)
        self.assertEqual(len(complete.SCENARIOS), 28)
        self.assertEqual(len(complete.PROXY_MODELS), 6)
        self.assertEqual(selection.DIMENSIONS, "BCDEF")


class NumericalBoundaryTests(unittest.TestCase):
    def test_exact_fisher_probability_ordering(self):
        self.assertAlmostEqual(blinded.fisher_two_sided(1, 9, 11, 3),
                               0.0027594561852200836, places=14)
        self.assertEqual(blinded.fisher_two_sided(0, 0, 0, 0), 1.0)

    def test_wilson_interval_and_empty_denominator(self):
        low, high = blinded.wilson(63, 63)
        self.assertGreater(low, 0.94)
        self.assertAlmostEqual(high, 1.0)
        self.assertTrue(all(math.isnan(value) for value in blinded.wilson(0, 0)))

    def test_frozen_parser_and_independent_binding(self):
        self.assertEqual(blinded.function_set("B; C, D;A; unsupported"), {"B", "C", "D"})
        first = blinded.bind_inputs([], [])
        second = blinded.bind_inputs([{"case_id": "C001"}], [])
        self.assertEqual(first.read_csv("phase1"), [])
        self.assertEqual(len(second.read_csv("phase1")), 1)
        with self.assertRaisesRegex(ValueError, "same 72 cases"):
            first.blinded_metrics()

    def test_function_selection_preserves_nonempty_eligible_set(self):
        row = {f"{dimension}_score_v2": str(score)
               for dimension, score in zip("BCDEF", [.8, .8, .72, .73, .2])}
        self.assertEqual(selection.primary(row, set("BCDEF")), "B")
        self.assertEqual(selection.select(row, set("BCDEF")), {"B", "C", "E"})
        self.assertEqual(selection.select(row, set()), set())
        for eligible in ({"D"}, {"E", "F"}, {"B", "D", "F"}):
            self.assertTrue(selection.select(row, eligible))

    def test_tied_average_ranks_and_correlation(self):
        np.testing.assert_array_equal(metrics.average_ranks_rows([[3, 1, 1, 4], [2, 2, 2, 2]]),
                                      [[3, 1.5, 1.5, 4], [2.5, 2.5, 2.5, 2.5]])
        np.testing.assert_allclose(metrics.rho_rows([[1, 2, 2, 4]], [[4, 2, 2, 1]]), [-1])
        self.assertTrue(np.isnan(metrics.rho_rows([[1, 1, 1]], [[1, 2, 3]])[0]))

    def test_empty_set_conventions_are_explicit(self):
        self.assertEqual(complete.jaccard(set(), set()), 1.0)
        self.assertEqual(complete.jaccard({"B"}, set()), 0.0)
        self.assertEqual(complete.jaccard({"B", "C"}, {"C", "D"}), 1 / 3)

    def test_regression_detects_changed_cells_and_headers(self):
        reference = b"field,value\r\none,2\r\n"
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary)
            for content, expected in ((reference, True),
                                      (b"field,value\r\none,3\r\n", False),
                                      (b"other,value\r\none,2\r\n", False)):
                (output / "table.csv").write_bytes(content)
                report = complete.compare_regression(output, {"table.csv": reference})
                self.assertEqual(report["all_existing_table_values_identical"], expected)

    def test_released_input_and_reference_directories_are_protected(self):
        for directory in (ROOT / "data" / "bad-output", ROOT / "expected" / "bad-output"):
            with self.assertRaisesRegex(ValueError, "read-only"):
                complete.main(directory)


class SummaryPointEstimateTests(unittest.TestCase):
    def test_all_phase1_points_and_detailed_judgments_reproduce(self):
        archive = CompleteArchive()
        phase, _, _ = archive.phase1_vectors()
        specs = {r["case_id"]: r for r in archive.csv("holdout_specification")}
        points = summaries.phase1_points(phase, specs)
        report = summaries.verify_historical(points, archive.csv("phase1_metrics"), "Phase 1")
        self.assertEqual(report["point_estimates_checked"], 46)
        counts = summaries.function_judgment_counts(phase, archive.csv("phase1_function_judgments"))
        self.assertEqual(sum(r["system_selected_label_count"] for r in counts
                             if r["reviewer"] == "B" and r["judgment"] == "Unclear"), 2)

    def test_phase2_secondary_points_remain_separate(self):
        archive = CompleteArchive()
        phase, _, _ = archive.phase1_vectors()
        points = summaries.phase2_points(archive.csv("phase2_cases"), {r["case_id"]: r for r in phase})
        reference = summaries.read_table(ROOT / "expected/historical/phase2_metrics.csv")
        report = summaries.verify_historical(points, reference, "Phase 2")
        self.assertEqual(report["point_estimates_checked"], 103)
        overall = next(r for r in points if r["component"] == "Phase 2 joint support"
                       and r["metric"] == "Both reviewers at least partially support Overall interpretation support")
        self.assertEqual((overall["count"], overall["n"]), (67, 72))
        self.assertFalse(report["historical_intervals_recomputed"])


if __name__ == "__main__":
    unittest.main()

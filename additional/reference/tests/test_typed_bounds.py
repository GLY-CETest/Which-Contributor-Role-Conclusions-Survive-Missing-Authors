"""Synthetic-only typed proof/implementation tests. Does not read empirical runs."""
from collections import Counter
import random
import unittest

import independent_raw
import minimal_methods
from test_minimal_methods import Fixture
import typed_bounds
import typed_checker


class TypedTests(unittest.TestCase):
    assignments_checked = 0

    def verify_fixture(self, fixture):
        graph, blob, manifest = fixture.compile()
        compiled = minimal_methods.CompiledSlice(graph, manifest)
        raw = independent_raw.RawSlice(blob, manifest)
        supplies = {t: sum(compiled.kinds[o] == t for o in compiled.missing)
                    for t in ("COMMIT", "COMMENT", "ISSUE", "PULL", "REVIEW")}
        gate = "INPUT_PRECONDITIONS_PASS" if all(len(v) <= 1 for v in compiled.known.values()) else "REJECT"
        results = []
        for model in ("R", "T", "P"):
            audit = minimal_methods.audit_simple(compiled, model)
            result = typed_bounds.compute(audit, supplies, gate)
            if gate != "INPUT_PRECONDITIONS_PASS":
                self.assertEqual(result["status"], "pending_review")
                self.assertNotIn("typed_upper", result)
                continue
            oracle = independent_raw.enumerate_oracle(raw, model, seconds=30)
            self.assertEqual(oracle["status"], "complete")
            self.__class__.assignments_checked += oracle["assignments_checked"]
            checked = typed_checker.verify(result, audit, supplies, oracle)
            self.assertEqual(checked["status"], "pass")
            self.assertTrue(checked["oracle_checked"])
            self.assertLessEqual(result["upper"], audit["queries"][typed_bounds.QUERY]["L1"]["upper"])
            results.append(result)
        return results

    def test_known_capacity_fixture_new_order_certificate(self):
        f = Fixture(types=("USER", "USER", "USER")); u, v, _ = f.users
        f.object("ISSUE", (u,)); parent = f.object("ISSUE", (v,))
        comment = f.object("COMMENT"); f.edge(comment, parent, "HAS_PARENT")
        f.object("ISSUE")  # Extra Issue cannot serve as positive REP/COM resource.
        for result in self.verify_fixture(f):
            self.assertEqual(result["L1_upper"], 0)
            self.assertEqual(result["typed_upper"], -1)
            self.assertTrue(result["new_universal_classification"])

    def test_fixed_multi_author_not_silently_admitted(self):
        f = Fixture(); f.object("ISSUE", f.users[:2]); f.object("COMMENT")
        self.verify_fixture(f)

    def test_zero_missing_and_empty_population(self):
        self.verify_fixture(Fixture(types=()))
        f = Fixture(); f.object("ISSUE", (f.users[0],)); self.verify_fixture(f)

    def test_missing_parent_comment_and_shared_reactions(self):
        f = Fixture(); parent = f.object("ISSUE"); c = f.object("COMMENT"); f.edge(c, parent, "HAS_PARENT")
        for u in f.users: f.edge(u, c, "REACTS")
        self.verify_fixture(f)

    def test_raw_oracle_contradiction_fails_closed(self):
        audit = {"anchor_profiles": {1: 2}, "floor_profiles": {1: 2}, "ceiling_profiles": {1: 2},
                 "population": 1, "missing": 0, "queries": {typed_bounds.QUERY: {"L1": {"lower": -1, "upper": -1, "classification": "universal_true"}}}}
        types = {t: 0 for t in ("COMMIT", "COMMENT", "ISSUE", "PULL", "REVIEW")}
        result = typed_bounds.compute(audit, types, "INPUT_PRECONDITIONS_PASS")
        bad = {"status": "complete", "exact": True, "extrema": {typed_bounds.QUERY: {"min": 0, "max": 0, "max_assignment": {}}}}
        with self.assertRaisesRegex(ValueError, "contradicted"):
            typed_checker.verify(result, audit, types, bad)

    def test_fixed_seed_single_author_stress(self):
        for seed in range(25):
            rng = random.Random("EBCE-typed-v1:" + str(seed)); f = Fixture()
            objs = []
            missing_left = 3
            for typ in ("ISSUE", "PULL", "REVIEW", "COMMIT", "COMMENT", "COMMENT"):
                known = missing_left == 0 or rng.random() < 0.6
                authors = (rng.choice(f.users),) if known else ()
                missing_left -= not known
                objs.append(f.object(typ, authors))
            for c in objs[-2:]:
                if rng.random() < 0.85: f.edge(c, rng.choice(objs[:3]), "HAS_PARENT")
            if rng.random() < 0.5: f.edge(objs[1], objs[3], "MERGED_AS")
            for u in f.users:
                for target in objs[:3] + objs[-2:]:
                    if rng.random() < 0.3: f.edge(u, target, "REACTS")
            self.verify_fixture(f)

    @classmethod
    def tearDownClass(cls):
        print(f"TYPED_SYNTHETIC_ASSIGNMENTS_CHECKED={cls.assignments_checked}")


if __name__ == "__main__":
    unittest.main()

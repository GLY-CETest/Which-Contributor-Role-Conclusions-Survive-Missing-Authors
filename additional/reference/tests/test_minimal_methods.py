"""Only generated synthetic fixtures. Never opens external empirical graphs."""
import copy
import hashlib
import json
import random
import unittest
import zlib

import independent_raw as independent
import minimal_methods as methods

NAMES = {1: "DEV", 2: "REP", 4: "MER", 8: "REV", 16: "COM", 32: "CHE"}


class Fixture:
    def __init__(self, types=("USER", "USER", "BOT")):
        self.addresses = [["sourcecred", "github", "REPO", "fixture", "one"]]
        self.nodes = [{"index": 0}]
        self.edges = []
        self.users = []
        for k, typ in enumerate(types):
            i = len(self.nodes)
            self.addresses.append(["sourcecred", "github", "USERLIKE", typ, f"u{k}"])
            self.nodes.append({"index": i})
            self.users.append(i)
            self.edge(i, 0, "MENTIONS")  # A roleless incident account is still counted.

    def object(self, typ, authors=()):
        i = len(self.nodes)
        if typ == "COMMENT":
            address = ["sourcecred", "github", typ, "ISSUE", "fixture", "one", "0", str(i)]
        elif typ == "COMMIT":
            address = ["sourcecred", "github", typ, "opaque" + str(i)]
        else:
            address = ["sourcecred", "github", typ, "fixture", "one", str(i)]
        self.addresses.append(address)
        self.nodes.append({"index": i, "description": f"https://github.com/fixture/one/commit/{i}"})
        for u in authors:
            self.edge(u, i, "AUTHORS")
        return i

    def edge(self, src, dst, relation):
        self.edges.append({"srcIndex": src, "dstIndex": dst,
                           "address": ["sourcecred", "github", relation, str(len(self.edges))]})

    def compile(self):
        graph = {"sortedNodeAddresses": self.addresses, "nodes": self.nodes, "edges": self.edges}
        blob = zlib.compress(json.dumps([{}, {"graphJSON": [{}, graph]}]).encode())
        core = sorted(i for i in range(len(self.nodes)) if i not in self.users)
        manifest = {"unit": "synthetic::fixture/one", "source_sha256": hashlib.sha256(blob).hexdigest(),
                    "primary_node_indices": core, "U_R_indices": list(self.users),
                    "account_node_indices_before_masking": list(self.users),
                    "U_TP_indices": [i for i in self.users if self.addresses[i][3] == "USER"],
                    "role_edge_indices": [i for i, e in enumerate(self.edges) if e["address"][2]
                                          in {"AUTHORS", "REACTS", "MERGED_AS", "HAS_PARENT"}]}
        return graph, blob, manifest


def check_complete_fixture(fixture, testcase):
    graph, blob, manifest = fixture.compile()
    production = methods.CompiledSlice(graph, manifest)
    raw = independent.RawSlice(blob, manifest)
    checked = 0
    for model in methods.MODELS:
        audit = methods.audit_simple(production, model)
        def observe(assignment, profile, values):
            actual = production.evaluate(model, assignment)
            expected = {u: {name for bit, name in NAMES.items() if mask & bit} for u, mask in actual.items()}
            testcase.assertEqual(expected, profile)
            testcase.assertEqual(methods.objectives(actual), values)
            for u, mask in actual.items():
                testcase.assertEqual(audit["floor_profiles"][u] & ~mask, 0)
                testcase.assertEqual(mask & ~audit["ceiling_profiles"][u], 0)
            for query, value in values.items():
                for layer in ("L0", "L1"):
                    bounds = audit["queries"][query][layer]
                    testcase.assertLessEqual(bounds["lower"], value)
                    testcase.assertGreaterEqual(bounds["upper"], value)
        oracle = independent.enumerate_oracle(raw, model, seconds=30, observe=observe)
        testcase.assertEqual(oracle["status"], "complete")
        checked += oracle["assignments_checked"]
        for query, endpoint in oracle["extrema"].items():
            for direction in ("min", "max"):
                replay = independent.scores(raw.evaluate(model, endpoint[direction + "_assignment"]))[query]
                testcase.assertEqual(replay, endpoint[direction])
            for layer in ("L0", "L1"):
                bound = audit["queries"][query][layer]
                testcase.assertLessEqual(bound["lower"], endpoint["min"])
                testcase.assertGreaterEqual(bound["upper"], endpoint["max"])
    return checked


class SyntheticMethodsTests(unittest.TestCase):
    assignments_checked = 0

    def exercise(self, f):
        self.__class__.assignments_checked += check_complete_fixture(f, self)

    def test_own_precedence_with_fixed_multi_author(self):
        f = Fixture(); u, v, bot = f.users
        issue = f.object("ISSUE", (u, v))
        comment = f.object("COMMENT", (u,)); f.edge(comment, issue, "HAS_PARENT")
        f.edge(u, issue, "REACTS")
        graph, blob, manifest = f.compile()
        for model in methods.MODELS:
            self.assertEqual(independent.RawSlice(blob, manifest).evaluate(model, {})[u], {"REP"})
            self.assertEqual(methods.CompiledSlice(graph, manifest).evaluate(model, {})[u], methods.REP)
        self.exercise(f)

    def test_bot_author_remains_otherness_evidence(self):
        f = Fixture(); user, _, bot = f.users
        issue = f.object("ISSUE", (bot,))
        comment = f.object("COMMENT", (user,)); f.edge(comment, issue, "HAS_PARENT")
        f.edge(user, issue, "REACTS")
        graph, blob, manifest = f.compile()
        raw = independent.RawSlice(blob, manifest)
        self.assertIn(bot, raw.evaluate("R", {}))
        for model in ("T", "P"):
            profile = raw.evaluate(model, {})
            self.assertNotIn(bot, profile)
            self.assertEqual(profile[user], {"COM", "CHE"})
        self.exercise(f)

    def test_comment_routing_R_T_P(self):
        f = Fixture(); u, v, _ = f.users
        pull = f.object("PULL", (v,)); comment = f.object("COMMENT", (u,))
        f.edge(comment, pull, "HAS_PARENT")
        _, blob, manifest = f.compile(); raw = independent.RawSlice(blob, manifest)
        self.assertEqual(raw.evaluate("R", {})[u], {"COM"})
        self.assertEqual(raw.evaluate("T", {})[u], set())
        self.assertEqual(raw.evaluate("P", {})[u], {"REV"})
        self.exercise(f)

    def test_missing_comment_parent_coupling(self):
        f = Fixture(); u = f.users[0]
        issue = f.object("ISSUE"); comment = f.object("COMMENT"); f.edge(comment, issue, "HAS_PARENT")
        _, blob, manifest = f.compile(); raw = independent.RawSlice(blob, manifest)
        self.assertEqual(raw.evaluate("R", {issue: -1, comment: u})[u], {"COM"})
        self.assertEqual(raw.evaluate("R", {issue: u, comment: u})[u], {"REP"})
        self.exercise(f)

    def test_recipient_can_lose_REV_and_gain_DEV_under_P(self):
        f = Fixture(); u = f.users[0]
        pull = f.object("PULL"); comment = f.object("COMMENT", (u,)); f.edge(comment, pull, "HAS_PARENT")
        _, blob, manifest = f.compile(); raw = independent.RawSlice(blob, manifest)
        self.assertEqual(raw.evaluate("P", {pull: -1})[u], {"REV"})
        self.assertEqual(raw.evaluate("P", {pull: u})[u], {"DEV"})
        self.exercise(f)

    def test_shared_targets_parallel_reactions_neutral_comment(self):
        f = Fixture(); u, v, bot = f.users
        issue = f.object("ISSUE", (bot,)); c1 = f.object("COMMENT"); c2 = f.object("COMMENT")
        f.edge(c1, issue, "HAS_PARENT")  # c2 has no qualifying parent, hence neutral.
        for x in (u, v):
            f.edge(x, c1, "REACTS"); f.edge(x, c2, "REACTS")
        f.edge(u, c1, "REACTS")
        self.exercise(f)

    def test_fixed_multi_author_parent_with_missing_comment(self):
        f = Fixture(); u, v, bot = f.users
        issue = f.object("ISSUE", (u, bot)); c = f.object("COMMENT"); f.edge(c, issue, "HAS_PARENT")
        f.edge(v, c, "REACTS"); self.exercise(f)

    def test_merged_commit_and_review_routing(self):
        f = Fixture(); u, v, _ = f.users
        pull = f.object("PULL", (u,)); commit = f.object("COMMIT"); f.edge(pull, commit, "MERGED_AS")
        review = f.object("REVIEW", (v,)); c = f.object("COMMENT"); f.edge(c, review, "HAS_PARENT")
        self.exercise(f)

    def test_empty_population_and_zero_missing(self):
        f = Fixture(types=()); self.exercise(f)
        graph, _, manifest = f.compile(); audit = methods.audit_simple(methods.CompiledSlice(graph, manifest), "R")
        for query in audit["queries"].values():
            self.assertEqual(query["L0"]["classification"], "universal_false")

    def test_roleless_accounts_and_strict_ties(self):
        f = Fixture(types=("USER", "USER", "USER")); u, v, _ = f.users
        f.object("ISSUE", (u,)); f.object("COMMIT", (v,)); f.object("REVIEW", (v,))
        self.exercise(f)
        graph, _, manifest = f.compile(); audit = methods.audit_simple(methods.CompiledSlice(graph, manifest), "R")
        self.assertEqual(audit["population"], 3)
        self.assertEqual(audit["queries"]["strict_single_role_majority"]["anchor"], 0)
        self.assertEqual(audit["queries"]["strict_single_role_majority"]["L1"]["classification"], "universal_false")
        self.assertEqual(methods.label("REP_only_gt_COM_only", 0, 0), "universal_false")

    def test_multiple_qualifying_parents_union_envelope(self):
        f = Fixture(); u, v, _ = f.users
        issue = f.object("ISSUE", (u,)); pull = f.object("PULL", (v,)); c = f.object("COMMENT")
        f.edge(c, issue, "HAS_PARENT"); f.edge(c, pull, "HAS_PARENT"); self.exercise(f)

    def test_complete_domain_rejects_missing_slot_extra_slot_and_bot_in_T(self):
        f = Fixture(); issue = f.object("ISSUE")
        graph, blob, manifest = f.compile(); core = methods.CompiledSlice(graph, manifest); raw = independent.RawSlice(blob, manifest)
        for target in (core, raw):
            with self.assertRaises(ValueError): target.evaluate("R", {})
            with self.assertRaises(ValueError): target.evaluate("R", {issue: -1, 0: -1})
            with self.assertRaises(ValueError): target.evaluate("T", {issue: f.users[-1]})

    def test_independent_projection_rejects_deleted_population(self):
        f = Fixture(); _, blob, manifest = f.compile()
        manifest["U_R_indices"] = manifest["U_R_indices"][:-1]
        with self.assertRaises(ValueError): independent.RawSlice(blob, manifest)

    def test_domain_cap_and_timeout_are_not_exact(self):
        self.assertEqual(independent.domain_size(99, 0), 1)
        self.assertEqual(independent.domain_size(0, 100000), 1)
        self.assertIsNone(independent.domain_size(1000000, 1000000))
        f = Fixture(); f.object("ISSUE"); _, blob, manifest = f.compile(); raw = independent.RawSlice(blob, manifest)
        r = independent.enumerate_oracle(raw, "R", seconds=0)
        self.assertEqual(r["status"], "timeout"); self.assertFalse(r["exact"])
        r = independent.enumerate_oracle(raw, "R", limit=1)
        self.assertEqual(r["status"], "not_applicable_domain_limit"); self.assertFalse(r["exact"])

    def test_deterministic_small_schema_stress(self):
        for seed in range(20):
            rng = random.Random("EBCE-synthetic-contract-v1:" + str(seed))
            f = Fixture()
            kinds = ["ISSUE", "PULL", "REVIEW", "COMMIT", "COMMENT", "COMMENT"]
            objs = []
            missing_budget = 3
            for typ in kinds:
                authors = ()
                if missing_budget == 0 or rng.random() < 0.55:
                    authors = rng.sample(f.users, 2 if rng.random() < 0.4 else 1)
                else:
                    missing_budget -= 1
                objs.append(f.object(typ, authors))
            for c in objs[-2:]:
                if rng.random() < 0.9: f.edge(c, rng.choice(objs[:3]), "HAS_PARENT")
            if rng.random() < 0.5: f.edge(objs[1], objs[3], "MERGED_AS")
            for u in f.users:
                for o in objs[:3] + objs[-2:]:
                    if rng.random() < 0.3: f.edge(u, o, "REACTS")
            self.exercise(f)

    @classmethod
    def tearDownClass(cls):
        print(f"SYNTHETIC_ASSIGNMENTS_CHECKED={cls.assignments_checked}")


if __name__ == "__main__":
    unittest.main()

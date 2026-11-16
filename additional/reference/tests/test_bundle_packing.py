"""Pure synthetic packing/coverage tests; never read experimental graphs."""
import copy
import itertools
import random
import unittest

import bundle_packing as packing


def brute(families):
    """Independent full Cartesian choice enumeration, including nonselection."""
    accounts = sorted(families)
    maximum = 0
    for choice in itertools.product(*[[None, *families[u]] for u in accounts]):
        used = []
        value = 0
        valid = True
        for bundle in choice:
            if bundle is not None:
                if any(obj in used for obj in bundle):
                    valid = False
                    break
                used.extend(bundle)
                value += 1
        if valid:
            maximum = max(maximum, value)
    return maximum


class Tick:
    def __init__(self): self.value = -1
    def __call__(self):
        self.value += 1
        return self.value


class PackingTests(unittest.TestCase):
    def check(self, families, **kwargs):
        result = packing.solve(families, **kwargs)
        check = packing.verify_certificate(families, result)
        self.assertEqual(check['status'], 'pass')
        optimal = brute(families)
        self.assertLessEqual(result['lower'], optimal)
        self.assertGreaterEqual(result['upper'], optimal)
        if result['exact']:
            self.assertEqual(result['lower'], optimal)
            self.assertEqual(result['upper'], optimal)
        return result

    def test_empty_and_no_candidates(self):
        for families in ({}, {1: ()}, {1: (), 2: ()}):
            result = self.check(families)
            self.assertTrue(result['exact'])
            self.assertEqual(result['lower'], 0)

    def test_singleton_matching_cover(self):
        families = {1: ((10,), (11,)), 2: ((10,),), 3: ((11,), (12,)), 4: ((12,),)}
        result = self.check(families)
        self.assertTrue(result['exact'])
        self.assertEqual(result['lower'], 3)
        self.assertEqual(len(result['certificate']['nodes']), 1)
        self.assertEqual(result['certificate']['nodes'][0]['status'], 'singleton_leaf')

    def test_multiple_multirecipients(self):
        families = {1: ((0, 1), (2, 3)), 2: ((0, 2), (4, 5)), 3: ((1, 3), (4, 6)),
                    4: ((0,), (1,), (5,)), 5: ((2,), (3,), (6,))}
        result = self.check(families)
        self.assertEqual(result['stats']['multi_recipients'], 3)
        self.assertGreater(len(result['certificate']['nodes']), 1)

    def test_skip_multi_keeps_singleton(self):
        # Selecting recipient 1's multi bundle would block recipients 2 and 3.
        # Its singleton must survive the no-multi branch to attain three.
        families = {1: ((0, 1), (2,)), 2: ((0,),), 3: ((1,),)}
        result = self.check(families)
        self.assertEqual(result['lower'], 3)
        self.assertIn({'recipient': 1, 'bundle': [2]}, result['selection'])

    def test_overlap_not_size_capacity(self):
        families = {1: ((0, 1),), 2: ((0, 2),), 3: ((0, 3),)}
        result = self.check(families)
        self.assertEqual(result['lower'], 1)
        self.assertGreater(len(result['certificate']['nodes']), 1)

    def test_systematic_single_bundle_families(self):
        checked = 0
        for m in range(1, 5):
            subsets = [tuple(o for o in range(m) if mask & (1 << o)) for mask in range(1, 1 << m)]
            for n in range(1, min(3, len(subsets)) + 1):
                for chosen in itertools.combinations(subsets, n):
                    families = {u: (bundle,) for u, bundle in enumerate(chosen)}
                    self.check(families)
                    checked += 1
        self.assertEqual(checked, 646)

    def test_random_alternative_families(self):
        rng = random.Random(80419)
        for _ in range(1200):
            m = rng.randrange(1, 7)
            subsets = [tuple(o for o in range(m) if mask & (1 << o)) for mask in range(1, 1 << m)]
            families = {u: tuple(rng.sample(subsets, rng.randrange(min(3, len(subsets)) + 1)))
                        for u in range(rng.randrange(1, 5))}
            self.check(families)

    def test_node_budgets(self):
        families = {1: ((0, 1), (2, 3)), 2: ((0, 2), (1, 3)), 3: ((0, 3), (1, 2)), 4: ((3,),)}
        for count in range(15):
            result = self.check(families, max_nodes=count)
            self.assertLessEqual(result['stats']['visited_nodes'], count)
            if count == 0:
                self.assertFalse(result['exact'])
                self.assertEqual(result['status'], 'node_limit')

    def test_timeout_at_many_internal_boundaries(self):
        families = {1: ((0, 1), (2,)), 2: ((0, 2), (3,)), 3: ((1, 2), (3, 4)), 4: ((4,),)}
        interrupted = 0
        for ticks in range(0, 400, 3):
            result = self.check(families, time_limit=ticks, clock=Tick())
            if result['status'] == 'time_limit':
                interrupted += 1
                self.assertFalse(result['exact'])
        self.assertGreater(interrupted, 10)

    def test_long_augmenting_path_without_recursion(self):
        n = 1500
        families = {u: ((u,), (u + 1,)) for u in range(n)}
        families[n] = ((0,),)
        result = packing.solve(families)
        self.assertEqual(result['lower'], n + 1)
        self.assertTrue(result['exact'])
        self.assertEqual(packing.verify_certificate(families, result)['status'], 'pass')

    def test_bad_family_schema(self):
        for families in ({True: ((1,),)}, {1: ((True,),)}, {1: ((),)}, {1: ((1, 1),)}, {1: None}):
            with self.assertRaises(ValueError): packing.solve(families)
        for kwargs in ({'time_limit': -1}, {'time_limit': float('nan')}, {'max_nodes': -1}, {'max_nodes': True}):
            with self.assertRaises(ValueError): packing.solve({}, **kwargs)

    def test_canonical_duplicates_and_permutations(self):
        result = self.check({2: ((3, 1), (1, 3)), 1: ((2,),)})
        self.assertEqual(result['lower'], 2)
        packing.verify_certificate({1: ((2,),), 2: ((1, 3),)}, result)

    def test_certificate_tampering(self):
        families = {1: ((0, 1),), 2: ((0, 2),), 3: ((0, 3),)}
        good = self.check(families)
        bad = copy.deepcopy(good)
        expanded = next(n for n in bad['certificate']['nodes'] if n['status'] == 'expanded')
        expanded['children'].pop()
        with self.assertRaises(ValueError): packing.verify_certificate(families, bad)
        bad = copy.deepcopy(good)
        bad['certificate']['nodes'][0]['bound']['cover_recipients'] = []
        bad['certificate']['nodes'][0]['bound']['cover_objects'] = []
        with self.assertRaises(ValueError): packing.verify_certificate(families, bad)
        bad = copy.deepcopy(good)
        bad['selection'] = [{'recipient': 1, 'bundle': [0, 1]}, {'recipient': 2, 'bundle': [0, 2]}]
        bad['lower'] = 2
        with self.assertRaises(ValueError): packing.verify_certificate(families, bad)
        partial = self.check(families, max_nodes=0)
        partial['status'], partial['exact'] = 'complete', True
        with self.assertRaises(ValueError): packing.verify_certificate(families, partial)


if __name__ == '__main__':
    unittest.main()

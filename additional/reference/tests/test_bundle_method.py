"""Synthetic compiler -> general packing -> certificate -> independent raw replay."""
import random
import time
import unittest
import bundle_method
import bundle_packing
import independent_raw
import minimal_methods
import typed_bounds
from test_minimal_methods import Fixture

class BundleMethodTests(unittest.TestCase):
    assignments_checked=0

    def exercise(self,f,max_nodes=50000):
        g,b,m=f.compile();v=minimal_methods.CompiledSlice(g,m);raw=independent_raw.RawSlice(b,m)
        result=[]
        for model in ('R','T','P'):
            audit=minimal_methods.audit_simple(v,model)
            supply={k:sum(v.kinds[o]==k for o in v.missing) for k in ('COMMENT','COMMIT','PULL','REVIEW','ISSUE')}
            typed=typed_bounds.compute(audit,supply,'INPUT_PRECONDITIONS_PASS');typed['status']='verified_typed_bound'
            oracle=independent_raw.enumerate_oracle(raw,model,seconds=10)
            self.assertEqual(oracle['status'],'complete');self.__class__.assignments_checked+=oracle['assignments_checked']
            out=bundle_method.compute(v,raw,model,audit,typed,oracle,time.monotonic()+10,max_nodes=max_nodes)
            r=out['result'];self.assertEqual(r['status'],'verified_bundle_result')
            self.assertLessEqual(r['upper_endpoint_lower'],oracle['extrema'][bundle_method.QUERY]['max'])
            self.assertGreaterEqual(r['upper'],oracle['extrema'][bundle_method.QUERY]['max'])
            self.assertFalse(r['interval_exact'])
            self.assertEqual(bundle_packing.verify_certificate(out['problem']['families'],out['packing'])['status'],'pass')
            if r['search_complete']:
                self.assertTrue(r['upper_endpoint_exact'])
                self.assertEqual(r['upper'],oracle['extrema'][bundle_method.QUERY]['max'])
            else:self.assertFalse(r['upper_endpoint_exact'])
            result.append(out)
        return result

    def test_three_multi_recipient_overlap_strictly_improves_typed(self):
        f=Fixture(types=('USER','USER','USER','BOT')); *us,bot=f.users
        p=f.object('ISSUE',(bot,)); f.object('COMMIT',(bot,));cs=[]
        for _ in range(4):
            c=f.object('COMMENT');f.edge(c,p,'HAS_PARENT');cs.append(c)
        for u,j in zip(us,(1,2,3)):
            for c in (cs[0],cs[j]):f.edge(u,c,'REACTS')
        for out in self.exercise(f):
            self.assertTrue(out['result']['upper_tightened'])
            self.assertEqual(out['result']['upper'],1)
            self.assertEqual(out['result']['multi_bundle_recipients'],3)
            self.assertGreater(out['packing']['stats']['visited_nodes'],1)

    def test_partial_search_does_not_claim_exact_or_variable_from_only_nonnegative(self):
        f=Fixture(types=('USER','USER','BOT'));u,v,bot=f.users
        p=f.object('ISSUE',(bot,));f.object('COMMIT',(bot,));cs=[]
        for _ in range(2):c=f.object('COMMENT');f.edge(c,p,'HAS_PARENT');cs.append(c)
        for actor in (u,v):
            for c in cs:f.edge(actor,c,'REACTS')
        for out in self.exercise(f,max_nodes=0):
            self.assertFalse(out['result']['search_complete'])
            self.assertFalse(out['result']['upper_endpoint_exact'])
            self.assertTrue(out['result']['counterexample_to_universal_REP_gt_COM'])
            self.assertFalse(out['result']['both_truth_values_have_witnesses'])

    def test_empty_zero_and_rep_departure(self):
        self.exercise(Fixture(types=()))
        f=Fixture();f.object('ISSUE',(f.users[0],));f.object('COMMIT');self.exercise(f)

    def test_fixed_seed_joint(self):
        for seed in range(25):
            rng=random.Random('bundle-joint:'+str(seed));f=Fixture();objs=[];left=3
            for typ in ('ISSUE','PULL','REVIEW','COMMIT','COMMENT','COMMENT'):
                known=left==0 or rng.random()<0.5;left-=not known
                objs.append(f.object(typ,(rng.choice(f.users),) if known else ()))
            for c in objs[-2:]:
                if rng.random()<0.9:f.edge(c,rng.choice(objs[:3]),'HAS_PARENT')
            for u in f.users:
                for t in (*objs[:3],*objs[-2:]):
                    if rng.random()<0.35:f.edge(u,t,'REACTS')
            self.exercise(f)

    @classmethod
    def tearDownClass(cls):print('BUNDLE_JOINT_SYNTHETIC_ASSIGNMENTS_CHECKED=',cls.assignments_checked)

if __name__=='__main__':unittest.main()

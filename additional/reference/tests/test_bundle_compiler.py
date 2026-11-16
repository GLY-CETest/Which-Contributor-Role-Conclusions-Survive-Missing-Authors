"""Synthetic only: compare entire minimal families, not just an optimal score."""
import itertools
import random
import unittest

import bundle_compiler
import bundle_checker
import independent_raw
import minimal_methods
from test_minimal_methods import Fixture


def contribution(roles): return (roles=={'COM'})-(roles=={'REP'})


class BundleCompilerTests(unittest.TestCase):
    subsets_checked=0
    assignments_checked=0
    fixture_models_checked=0

    def exercise(self,f):
        graph,blob,manifest=f.compile()
        view=minimal_methods.CompiledSlice(graph,manifest)
        raw=independent_raw.RawSlice(blob,manifest)
        result=[]
        for model in ('R','T','P'):
            self.__class__.fixture_models_checked+=1
            anchor_raw=raw.evaluate(model,{o:-1 for o in raw.missing})
            prior=minimal_methods.audit_simple(view,model)
            problem=bundle_compiler.compile_families(view,model,prior['anchor_profiles'])
            self.assertEqual(bundle_checker.verify_family(raw,model,problem)['status'],'pass')
            local,_=bundle_checker.local_predicate(raw,model)
            full_families={}
            for u in sorted(raw.population(model)):
                minimal=[]
                for k in range(len(raw.missing)+1):
                    for S in itertools.combinations(raw.missing,k):
                        self.__class__.subsets_checked+=1
                        a={o:u if o in S else -1 for o in raw.missing}
                        actual=raw.evaluate(model,a)[u]
                        self.assertEqual(local(u,S),actual)
                        gain=contribution(actual)-contribution(anchor_raw[u])
                        self.assertLessEqual(gain,1)
                        if gain>0 and not any(set(b)<=set(S) for b in minimal): minimal.append(S)
                full_families[u]=tuple(sorted(minimal,key=lambda b:(len(b),b)))
            self.assertEqual(problem['families'],full_families)
            maximum=None
            for authors in itertools.product((-1,*sorted(raw.population(model))),repeat=len(raw.missing)):
                self.__class__.assignments_checked+=1
                assignment=dict(zip(raw.missing,authors))
                profiles=raw.evaluate(model,assignment)
                score=sum(map(contribution,profiles.values()))
                maximum=score if maximum is None else max(maximum,score)
                # Every positive recipient can shrink to a complete listed bundle;
                # the shrunken bundles are necessarily mutually disjoint.
                selected=[]
                for u,roles in profiles.items():
                    gain=contribution(roles)-contribution(anchor_raw[u])
                    if gain>0:
                        received={o for o,a in assignment.items() if a==u}
                        choices=[b for b in full_families[u] if set(b)<=received]
                        self.assertTrue(choices)
                        selected.append((u,choices[0]))
                replay=bundle_checker.replay_selected(raw,model,problem,selected)
                self.assertGreaterEqual(replay['F'],score)
            result.append((model,problem,maximum))
        return result

    def test_empty_zero_and_roleless_accounts(self):
        self.exercise(Fixture(types=()))
        f=Fixture(); f.object('ISSUE',(f.users[0],)); self.exercise(f)

    def test_missing_parent_coupled_comment_not_upward_closed(self):
        f=Fixture(); issue=f.object('ISSUE'); c=f.object('COMMENT'); f.edge(c,issue,'HAS_PARENT')
        for _,p,_ in self.exercise(f):
            for u in p['population']:
                self.assertEqual(p['families'][u],((c,),))
                self.assertNotIn((issue,c),p['families'][u])

    def test_neutral_reaction_targets_all_productive_alternatives_R_T_P(self):
        f=Fixture(types=('USER','USER','BOT')); u,v,bot=f.users
        pull=f.object('PULL',(bot,)); issue=f.object('ISSUE',(bot,))
        neutral=f.object('COMMENT'); f.edge(neutral,pull,'HAS_PARENT')
        productive=[]
        for _ in range(2):
            c=f.object('COMMENT'); f.edge(c,issue,'HAS_PARENT'); productive.append(c)
        for actor in (u,v): f.edge(actor,neutral,'REACTS')
        results=dict((m,p) for m,p,_ in self.exercise(f))
        self.assertEqual(results['R']['families'][u],((neutral,),))
        self.assertEqual(results['T']['families'][u],tuple((neutral,c) for c in productive))
        self.assertEqual(results['P']['families'][u],())

    def test_COM_CHE_retains_COM_with_only_neutral_targets(self):
        f=Fixture(); u,v,bot=f.users
        issue=f.object('ISSUE',(bot,)); own=f.object('COMMENT',(u,)); f.edge(own,issue,'HAS_PARENT')
        c=f.object('COMMENT')  # no parent => neutral even under R
        f.edge(u,c,'REACTS')
        for _,p,_ in self.exercise(f): self.assertEqual(p['families'][u],((c,),))

    def test_fixed_other_witness_and_known_own_target(self):
        f=Fixture(); u,v,bot=f.users
        issue=f.object('ISSUE',(bot,)); own=f.object('COMMENT',(u,)); f.edge(own,issue,'HAS_PARENT')
        c=f.object('COMMENT'); f.edge(c,issue,'HAS_PARENT')
        f.edge(u,own,'REACTS')  # own target must not block
        f.edge(u,c,'REACTS'); f.edge(v,c,'REACTS'); f.edge(v,issue,'REACTS')
        for _,p,_ in self.exercise(f):
            self.assertEqual(p['families'][u],((c,),))
            self.assertEqual(p['families'][v],())

    def test_shared_Q_duplicate_reaction_multi_recipient(self):
        f=Fixture(types=('USER','USER','USER','BOT')); *users,bot=f.users
        issue=f.object('ISSUE',(bot,)); cs=[]
        for _ in range(3):
            c=f.object('COMMENT'); f.edge(c,issue,'HAS_PARENT'); cs.append(c)
        for u, pair in zip(users,((0,1),(1,2),(0,2))):
            for i in pair: f.edge(u,cs[i],'REACTS')
        f.edge(users[0],cs[0],'REACTS')
        for _,p,maximum in self.exercise(f):
            self.assertEqual(sum(len(b)>1 for fam in p['families'].values() for b in fam),3)
            self.assertEqual(maximum-p['anchor_F'],1)

    def test_REP_departure_coding_and_comment_routes(self):
        f=Fixture(); u,v,bot=f.users
        issue=f.object('ISSUE',(u,)); other=f.object('ISSUE',(bot,))
        owncomment=f.object('COMMENT'); f.edge(owncomment,issue,'HAS_PARENT')
        othercomment=f.object('COMMENT'); f.edge(othercomment,other,'HAS_PARENT')
        pull=f.object('PULL',(v,)); commit=f.object('COMMIT'); f.edge(pull,commit,'MERGED_AS')
        for _,p,_ in self.exercise(f): self.assertEqual(p['families'][u],((othercomment,),(commit,)))

    def test_noncomment_reaction_target_blocks_CHE_removal(self):
        f=Fixture(); u=f.users[0]; issue=f.object('ISSUE'); c=f.object('COMMENT'); f.edge(c,issue,'HAS_PARENT');f.edge(u,issue,'REACTS')
        for _,p,_ in self.exercise(f): self.assertEqual(p['families'][u],())

    def test_bot_counted_only_R_but_known_evidence_retained(self):
        f=Fixture(); u,v,bot=f.users
        issue=f.object('ISSUE',(bot,)); c=f.object('COMMENT'); f.edge(c,issue,'HAS_PARENT'); f.edge(u,c,'REACTS')
        for m,p,_ in self.exercise(f):
            self.assertEqual(bot in p['population'],m=='R')
            self.assertEqual(p['families'][u],((c,),))

    def test_multi_author_and_multi_parent_rejected_not_repaired(self):
        for multi in ('author','parent'):
            f=Fixture(); u,v,_=f.users
            issue=f.object('ISSUE',(u,v) if multi=='author' else (u,))
            pull=f.object('PULL',(v,));c=f.object('COMMENT');f.edge(c,issue,'HAS_PARENT')
            if multi=='parent': f.edge(c,pull,'HAS_PARENT')
            g,b,m=f.compile(); view=minimal_methods.CompiledSlice(g,m);raw=independent_raw.RawSlice(b,m)
            with self.assertRaises(ValueError): bundle_compiler.compile_families(view,'R')
            with self.assertRaises(ValueError): bundle_checker.regenerate_families(raw,'R')

    def test_prior_anchor_mismatch_rejected(self):
        f=Fixture(); g,_,m=f.compile(); view=minimal_methods.CompiledSlice(g,m)
        with self.assertRaisesRegex(ValueError,'anchor'):
            bundle_compiler.compile_families(view,'R',{u:2 for u in f.users})

    def test_fixed_seed_full_family_stress(self):
        for seed in range(40):
            rng=random.Random('EBCE-general-bundle-v1:'+str(seed)); f=Fixture(); objects=[]; budget=3
            for typ in ('ISSUE','PULL','REVIEW','COMMIT','COMMENT','COMMENT'):
                known=budget==0 or rng.random()<0.55
                authors=(rng.choice(f.users),) if known else ()
                budget-=not known
                objects.append(f.object(typ,authors))
            for c in objects[-2:]:
                if rng.random()<0.85:f.edge(c,rng.choice(objects[:3]),'HAS_PARENT')
            if rng.random()<0.5:f.edge(objects[1],objects[3],'MERGED_AS')
            for u in f.users:
                for target in (*objects[:3],*objects[-2:]):
                    if rng.random()<0.25:f.edge(u,target,'REACTS')
            self.exercise(f)

    @classmethod
    def tearDownClass(cls):
        print('BUNDLE_SYNTHETIC_FIXTURE_MODELS=',cls.fixture_models_checked)
        print('BUNDLE_SYNTHETIC_SUBSETS_CHECKED=',cls.subsets_checked)
        print('BUNDLE_SYNTHETIC_ASSIGNMENTS_CHECKED=',cls.assignments_checked)

if __name__=='__main__':unittest.main()

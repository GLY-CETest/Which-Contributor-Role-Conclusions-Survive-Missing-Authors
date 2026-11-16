"""Pure generated graph fixtures. No empirical sources or real mask computation."""
import copy,hashlib,json,unittest,zlib
from collections import defaultdict
from unittest import mock
import mask_generator as generator
import mask_checker as checker

COMMIT='a'*40
SEED='EBCE-expansion-v1-1'
class Fixture:
    def __init__(self,mentions=True):
        self.a=[['sourcecred','github','REPO','fixture','one']]
        self.n=[{'index':0}];self.e=[];self.users=[]
        for typ in ('USER','USER','BOT'):
            i=len(self.a);self.a.append(['sourcecred','github','USERLIKE',typ,'u'+str(i)])
            self.n.append({'index':i});self.users.append(i)
            if mentions:self.edge(i,0,'MENTIONS')
    def edge(self,s,t,rel):
        self.e.append({'srcIndex':s,'dstIndex':t,'address':['sourcecred','github',rel,str(len(self.e))]})
    def object(self,kind,authors=()):
        i=len(self.a)
        a=['sourcecred','github',kind,'opaque'+str(i)] if kind=='COMMIT' else \
            ['sourcecred','github',kind,'ISSUE','fixture','one','0',str(i)] if kind=='COMMENT' else \
            ['sourcecred','github',kind,'fixture','one',str(i)]
        self.a.append(a);self.n.append({'index':i,'description':'https://github.com/fixture/one/commit/'+str(i)})
        for u in authors:self.edge(u,i,'AUTHORS')
        return i
    def compile(self):
        graph={'sortedNodeAddresses':self.a,'nodes':self.n,'edges':self.e}
        blob=zlib.compress(json.dumps([{}, {'graphJSON':[{},graph]}]).encode())
        core=[i for i in range(len(self.a)) if i not in self.users];objects=set(core)-{0}
        authors=defaultdict(set);parents=defaultdict(set);accounts=set();roles=[]
        for index,e in enumerate(self.e):
            s,t,rel=e['srcIndex'],e['dstIndex'],e['address'][2]
            if s in core or t in core:
                accounts.update(i for i in (s,t) if i in self.users)
            if rel in ('AUTHORS','REACTS','HAS_PARENT','MERGED_AS'):roles.append(index)
            if rel=='AUTHORS':authors[t].add(s)
            if rel=='HAS_PARENT' and self.a[s][2]=='COMMENT' and self.a[t][2] in ('ISSUE','PULL','REVIEW'):parents[s].add(t)
        natural=[o for o in objects if not authors[o]];multi=sum(len(authors[o])>1 for o in objects)
        adm={'unit':'synthetic::fixture/one','eligible_objects':len(objects),'natural_authorless_slots':len(natural),
            'object_counts_by_type':{kind:sum(self.a[o][2]==kind for o in objects) for kind in generator.TYPES},
            'authorless_by_type':{kind:sum(self.a[o][2]==kind for o in natural) for kind in generator.TYPES},
            'counted_R_accounts':len(accounts),'counted_TP_USER_accounts':sum(self.a[u][3]=='USER' for u in accounts),
            'fixed_BOT_nodes':sum(self.a[u][3]=='BOT' for u in accounts),'known_multi_author_objects':multi,
            'multiple_qualifying_parents':sum(len(ps)>1 for ps in parents.values()),'invalid_role_edges':0,
            'cross_repo_role_dependencies':0,'nonrole_boundary_edges':0,'instance_unmapped_eligible_objects':0,
            'zero_natural_missing':not natural,'no_eligible_objects':not objects,'empty_repo_slice':not objects and not accounts,
            'exact_input_gate':'INPUT_PRECONDITIONS_PASS' if not multi else 'REVIEW_MULTI'}
        manifest={'unit':adm['unit'],'source_file':'synthetic.source','source_sha256':hashlib.sha256(blob).hexdigest(),
            'protocol_sha256':'synthetic-old-protocol','primary_node_indices':core,
            'account_node_indices_before_masking':sorted(accounts),'U_R_indices':sorted(accounts),
            'U_TP_indices':sorted(u for u in accounts if self.a[u][3]=='USER'),'role_edge_indices':roles,
            'qualifying_dependency_closure_complete':True,'nonrole_boundary_edge_indices':[],'eligibility':adm}
        return blob,manifest

class MaskTests(unittest.TestCase):
    def exercise(self,f,scheme='C-object',seed=SEED):
        blob,m=f.compile();original=copy.deepcopy(m);context=generator.build_context(blob,m)
        with mock.patch('independent_raw.RawSlice.evaluate',side_effect=AssertionError('no role evaluation')):
            product=generator.generate(context,COMMIT,scheme,seed)
            result=checker.verify(blob,m,COMMIT,scheme,seed,product)
        self.assertEqual(result['status'],'pass');self.assertEqual(m,original)
        self.assertNotIn('entries',product['mask']);return product,blob,m
    def test_canonical_unicode_and_delimiters_are_exact_utf8(self):
        value=['a|b',['é','中','"','\\','\n']]
        expected='["a|b",["é","中","\\\"","\\\\","\\n"]]'.encode()
        self.assertEqual(generator.canonical(value),expected);self.assertEqual(checker._encode(value),expected)
        self.assertNotEqual(generator.canonical(['a|b','c']),generator.canonical(['a','b|c']))
        self.assertNotEqual(generator.canonical(['é']),generator.canonical(['e\u0301']))
        with self.assertRaises(ValueError):generator.canonical(['a',1])
    def test_per_type_floors_and_small_zero_groups(self):
        f=Fixture();u=f.users[0]
        for kind,n in zip(generator.TYPES,(19,20,39,40,0)):
            for _ in range(n):f.object(kind,(u,))
        p,_,_=self.exercise(f)
        self.assertEqual(p['mask']['counts']['new_by_type'],dict(zip(generator.TYPES,(0,1,1,2,0))))
    def test_same_author_parallel_edges_all_hidden_and_count_once(self):
        f=Fixture();u=f.users[0]
        for _ in range(20):o=f.object('ISSUE',(u,));f.edge(u,o,'AUTHORS')
        p,_,_=self.exercise(f);self.assertEqual(p['mask']['counts']['newly_masked'],1)
        self.assertEqual(p['mask']['counts']['masked_AUTHORS_edges'],2)
    def test_known_multi_never_becomes_eligible_or_gate_pass(self):
        f=Fixture();u,v,_=f.users
        for _ in range(20):f.object('ISSUE',(u,))
        multi=f.object('ISSUE',(u,v));p,_,_=self.exercise(f)
        self.assertNotIn(multi,p['mask']['newly_masked_indices'])
        self.assertEqual(p['mask']['original_exact_input_gate'],'REVIEW_MULTI')
    def test_shared_parent_and_duplicate_parent_edges_deduplicate(self):
        f=Fixture();u=f.users[0];parent=f.object('ISSUE',(u,))
        for _ in range(40):
            c=f.object('COMMENT',(u,));f.edge(c,parent,'HAS_PARENT');f.edge(c,parent,'HAS_PARENT')
        p,_,_=self.exercise(f,'C-pair');m=p['mask']
        self.assertEqual(m['selection_groups']['PAIR']['candidate_count'],40)
        self.assertEqual(m['counts']['selected_pairs'],2);self.assertEqual(m['counts']['newly_masked'],3)
        self.assertEqual(m['counts']['pair_endpoint_duplicates_removed'],1)
    def test_pair_qualification_requires_known_single_and_proper_parent_type(self):
        f=Fixture();u=f.users[0];commit=f.object('COMMIT',(u,));missing=f.object('ISSUE')
        for _ in range(40):
            c=f.object('COMMENT',(u,));f.edge(c,commit,'HAS_PARENT')
        c=f.object('COMMENT',(u,));f.edge(c,missing,'HAS_PARENT')
        p,_,_=self.exercise(f,'C-pair');self.assertEqual(p['mask']['selection_groups']['PAIR']['candidate_count'],0)
    def test_natural_slots_retained_not_selected(self):
        f=Fixture();u=f.users[0];natural=f.object('ISSUE')
        for _ in range(20):f.object('ISSUE',(u,))
        p,_,_=self.exercise(f);self.assertEqual(p['mask']['natural_missing_indices'],[natural])
        self.assertNotIn(natural,p['mask']['newly_masked_indices']);self.assertEqual(p['mask']['counts']['combined_missing'],2)
    def test_bot_holdout_external_only_in_TP(self):
        f=Fixture();bot=f.users[2]
        for _ in range(20):f.object('COMMIT',(bot,))
        p,_,_=self.exercise(f);entry=p['private_holdout']['entries'][0]
        self.assertEqual(entry['completion_representative'],{'R':bot,'T':-1,'P':-1})
        self.assertIn(bot,p['mask']['U_R_indices']);self.assertNotIn(bot,p['mask']['U_TP_indices'])
    def test_only_authorship_incidence_still_fixes_population(self):
        f=Fixture(mentions=False);sole_authors=[]
        for n in range(20):
            u=len(f.a);f.a.append(['sourcecred','github','USERLIKE','USER','sole'+str(n)])
            f.n.append({'index':u});f.users.append(u);sole_authors.append(u);f.object('ISSUE',(u,))
        p,_,_=self.exercise(f);self.assertEqual(p['mask']['U_R_indices'],sole_authors)
        chosen_author=p['private_holdout']['entries'][0]['author_index']
        remaining=[e for i,e in enumerate(f.e) if i not in p['mask']['masked_AUTHORS_edge_indices']]
        self.assertFalse(any(chosen_author in (e['srcIndex'],e['dstIndex']) for e in remaining))
        self.assertIn(chosen_author,p['mask']['U_TP_indices'])
    def test_forced_hash_ties_use_native_bytes_not_indices(self):
        f=Fixture();u=f.users[0]
        for _ in range(20):f.object('ISSUE',(u,))
        with mock.patch('mask_generator._digest',return_value=b'x'*32),mock.patch('mask_checker._digest',return_value=b'x'*32):
            p,_,_=self.exercise(f)
        expected=min((i for i,a in enumerate(f.a) if a[2]=='ISSUE'),key=lambda i:generator.canonical(f.a[i]))
        self.assertEqual(p['mask']['newly_masked_indices'],[expected])
    def test_all_six_prespecified_scenarios_deterministic(self):
        f=Fixture();u=f.users[0];parent=f.object('ISSUE',(u,))
        for _ in range(20):c=f.object('COMMENT',(u,));f.edge(c,parent,'HAS_PARENT')
        for scheme in generator.SCHEMES:
            for seed in generator.SEEDS:
                p,b,m=self.exercise(f,scheme,seed)
                self.assertEqual(p,generator.generate(generator.build_context(b,m),COMMIT,scheme,seed))
    def test_tampered_masks_holdout_and_domains_rejected(self):
        f=Fixture();u=f.users[0]
        for _ in range(20):f.object('ISSUE',(u,))
        p,b,m=self.exercise(f)
        for key in ('newly_masked_indices','natural_missing_indices','masked_AUTHORS_edge_indices','U_R_indices','selection_groups','method_execution_enabled'):
            bad=copy.deepcopy(p);bad['mask'][key]=None
            with self.subTest(key=key),self.assertRaises(ValueError):checker.verify(b,m,COMMIT,'C-object',SEED,bad)
        bad=copy.deepcopy(p);bad['private_holdout']['entries'][0]['completion_representative']['T']=-1
        with self.assertRaises(ValueError):checker.verify(b,m,COMMIT,'C-object',SEED,bad)
    def test_unprespecified_identity_and_source_drift_rejected(self):
        f=Fixture();b,m=f.compile();c=generator.build_context(b,m)
        for args in [('A'*40,'C-object',SEED),(COMMIT,'other',SEED),(COMMIT,'C-object','other')]:
            with self.assertRaises(ValueError):generator.generate(c,*args)
        with self.assertRaises(ValueError):generator.build_context(b+b'trailing',m)
    def test_duplicate_or_conflicting_native_node_identity_fails_closed(self):
        f=Fixture();f.a.append(f.a[0]);f.n.append({'index':len(f.a)-1})
        b,m=f.compile()
        with self.assertRaises(ValueError):generator.build_context(b,m)

if __name__=='__main__':unittest.main()

"""C-only composition tests over generated data, not empirical files."""
import copy,json,time,unittest
from unittest import mock
import bundle_method,c_method_core,independent_raw,mask_generator,masked_production,masked_raw
from test_mask_generation import Fixture,COMMIT,SEED

def fixture(kind='pair',multi=False):
    f=Fixture();u,v,bot=f.users
    if kind=='empty':return f
    p=f.object('ISSUE' if kind=='issue' else 'PULL',(v,))
    for _ in range(20):
        c=f.object('COMMENT',(u,));f.edge(c,p,'HAS_PARENT')
    if kind=='reaction':
        for c in [i for i,a in enumerate(f.a) if a[2]=='COMMENT']:f.edge(bot,c,'REACTS')
    if kind=='natural':f.object('COMMIT')
    if multi:f.object('REVIEW',(u,bot))
    return f

def views(f,scheme='C-pair'):
    blob,manifest=f.compile()
    mask=mask_generator.generate(mask_generator.build_context(blob,manifest),COMMIT,scheme,SEED)['mask']
    return masked_production.compile_masked(blob,manifest,mask),masked_raw.compile_masked(blob,manifest,mask),manifest

class CMethodCoreTests(unittest.TestCase):
    def test_full_composition_all_models_and_serialized_pass_bridge(self):
        checked=0
        for kind in ('empty','pair','issue','reaction','natural'):
            for scheme in ('C-object','C-pair'):
                view,raw,m=views(fixture(kind),scheme)
                for model in ('R','T','P'):
                    with self.subTest(kind=kind,scheme=scheme,model=model):
                        simple=c_method_core.simple(view,raw,model,m['eligibility']['exact_input_gate'])
                        oracle=c_method_core.oracle(view,raw,model,simple,5)
                        expected=independent_raw.enumerate_oracle(raw,model)
                        self.assertTrue(oracle['exact']);self.assertEqual(oracle['extrema'],expected['extrema'])
                        self.assertEqual(set(oracle['query_evidence']),set(c_method_core.QUERIES))
                        for evidence in oracle['query_evidence'].values():
                            self.assertTrue(evidence['exact_interval']);self.assertEqual(evidence['complete_raw_endpoint_replay'],'pass')
                        saved=json.loads(json.dumps(simple));saved_oracle=json.loads(json.dumps(oracle))
                        output=bundle_method.compute(view,raw,model,saved['audit'],saved['typed'],saved_oracle,time.monotonic()+5)
                        self.assertTrue(output['result']['upper_endpoint_exact'])
                        self.assertEqual(output['result']['upper'],expected['extrema']['REP_only_gt_COM_only']['max'])
                        checked+=oracle['assignments_checked']
        print('C_CORE_SYNTHETIC_COMPLETE_ASSIGNMENTS',checked)

    def test_original_multi_gate_preserved_for_typed_but_oracle_still_runs(self):
        view,raw,m=views(fixture(multi=True))
        for model in ('R','T','P'):
            simple=c_method_core.simple(view,raw,model,m['eligibility']['exact_input_gate'])
            self.assertEqual(simple['typed']['status'],'pending_review')
            self.assertTrue(c_method_core.oracle(view,raw,model,simple,5)['exact'])

    def test_oracle_domain_limit_never_becomes_exact_or_variable(self):
        f=fixture('natural')
        for _ in range(12):f.object('ISSUE')
        view,raw,m=views(f)
        simple=c_method_core.simple(view,raw,'R',m['eligibility']['exact_input_gate'])
        result=c_method_core.oracle(view,raw,'R',simple,1)
        self.assertEqual(result['status'],'not_applicable_domain_limit');self.assertFalse(result['exact'])
        self.assertEqual(result['query_evidence'],{});self.assertEqual(result['new_assignments_shared_by_three_queries'],0)

    def test_partial_oracle_replays_retained_extrema_but_not_exact_interval(self):
        view,raw,m=views(fixture())
        simple=c_method_core.simple(view,raw,'R',m['eligibility']['exact_input_gate'])
        complete=independent_raw.enumerate_oracle(raw,'R')
        partial={'status':'timeout','exact':False,'assignments_checked':complete['assignments_checked'],
                 'observed_extrema':complete['extrema']}
        with mock.patch.object(independent_raw,'enumerate_oracle',return_value=partial):
            result=c_method_core.oracle(view,raw,'R',simple,1)
        for evidence in result['query_evidence'].values():self.assertFalse(evidence['exact_interval'])
        with mock.patch.object(independent_raw,'enumerate_oracle',return_value={'status':'timeout','exact':False,'observed_extrema':{},'assignments_checked':0}):
            self.assertEqual(c_method_core.oracle(view,raw,'R',simple,1)['query_evidence'],{})

    def test_partial_oracle_bad_assignment_or_endpoint_rejected(self):
        view,raw,m=views(fixture());simple=c_method_core.simple(view,raw,'R',m['eligibility']['exact_input_gate'])
        complete=independent_raw.enumerate_oracle(raw,'R')
        for change in ('value','assignment'):
            partial={'status':'timeout','exact':False,'observed_extrema':copy.deepcopy(complete['extrema'])}
            e=partial['observed_extrema']['REP_only_gt_COM_only']
            if change=='value':e['min']-=1
            else:e['min_assignment']={}
            with mock.patch.object(independent_raw,'enumerate_oracle',return_value=partial),self.assertRaises(ValueError):
                c_method_core.oracle(view,raw,'R',simple,1)

    def test_partial_witness_combination_and_conflict_detection(self):
        result={'lower':-3,'upper':2,'upper_endpoint_exact':False,'upper_endpoint_lower':0,'anchor_F':0}
        oracle={'observed_extrema':{'REP_only_gt_COM_only':{'min':-1,'max':1}},
                'query_evidence':{'REP_only_gt_COM_only':{'complete_raw_endpoint_replay':'pass'}}}
        self.assertTrue(c_method_core.check_bundle_against_partial(result,oracle)['both_truth_values_from_all_saved_witnesses'])
        for mutation in ({'upper':0},{'lower':0},{'upper_endpoint_exact':True}):
            with self.assertRaises(ValueError):c_method_core.check_bundle_against_partial(dict(result,**mutation),oracle)
        with self.assertRaises(ValueError):c_method_core.check_bundle_against_partial(result,{'observed_extrema':oracle['observed_extrema']})
        self.assertEqual(c_method_core.check_bundle_against_partial(result,{})['status'],'not_applicable_no_accepted_partial_extrema')

    def test_C_increment_labels_deduplicate_partial_oracle_endpoints_and_variable(self):
        result={'lower':-3,'upper':2,'upper_endpoint_exact':True,'upper_endpoint_lower':2,'anchor_F':-1,
                'prior_typed_upper':2,'prior_upper_already_attained':False,'both_truth_values_have_witnesses':True}
        oracle={'observed_extrema':{'REP_only_gt_COM_only':{'min':-1,'max':2}},
                'query_evidence':{'REP_only_gt_COM_only':{'complete_raw_endpoint_replay':'pass','both_boolean_answers_witnessed':True}}}
        out=c_method_core.augment_bundle_evidence(result,oracle)
        self.assertTrue(out['C_prior_upper_already_attained_all_saved'])
        self.assertFalse(out['C_new_upper_attainment_evidence']);self.assertFalse(out['C_new_variable_over_saved_oracle'])
        fresh=c_method_core.augment_bundle_evidence(result,{})
        self.assertTrue(fresh['C_new_upper_attainment_evidence']);self.assertTrue(fresh['C_new_variable_over_saved_oracle'])

    def test_simple_detects_raw_production_disagreement_and_cancellation(self):
        view,raw,m=views(fixture())
        with mock.patch.object(raw,'evaluate',return_value={}),self.assertRaises(ValueError):
            c_method_core.simple(view,raw,'R',m['eligibility']['exact_input_gate'])
        with self.assertRaisesRegex(RuntimeError,'cancel'):
            c_method_core.simple(view,raw,'R',m['eligibility']['exact_input_gate'],lambda:(_ for _ in ()).throw(RuntimeError('cancel')))
        with self.assertRaises(ValueError):c_method_core.simple(view,raw,'unknown',m['eligibility']['exact_input_gate'])

if __name__=='__main__':unittest.main()

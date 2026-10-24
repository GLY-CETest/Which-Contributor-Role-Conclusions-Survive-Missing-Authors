"""Focused stored-evidence tests; not a full 20-stage execution."""
from collections import Counter
from copy import deepcopy
import importlib.util
import json
from pathlib import Path
import sys
import unittest

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('tp_promotion_under_test',ROOT/'science/code/promote_tp_remaining_order.py')
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)

def stored(model):
    return [(ROOT/f'{m.BASE}/{model}/{n}').read_bytes() for n in ('source_order_reporting.json','top10_order_witnesses.json')]+[(ROOT/'observed_run'/f'{m.FRESH}/{model}_VERIFICATION.json').read_bytes()]

class TPBaselineTests(unittest.TestCase):
    def test_fresh_binding_and_all_reference_values_preserved(self):
        for model in 'TP':
            b=stored(model);rows=m.baseline(model,*b);old=json.loads(b[0])
            self.assertEqual([(r['A'],r['B']) for r in rows],list(m.PAIRS))
            self.assertEqual([r['legacy'] for r in rows],old)
            for r,o in zip(rows,old):
                for k in ('A','B','A0','B0','attained_A','attained_B','budget','upper_B_minus_A','original_order_at_own_anchor'):
                    self.assertEqual(r[k],o[k])
                self.assertEqual(r['current_status'],o['reporting_status'])
                self.assertEqual(r['current_witness']['budget_kind'],'sufficient')
                self.assertFalse(r['summary_builder_performs_raw_graph_evaluation'])
                self.assertFalse(r['minimum_ranking_budget_claimed'])
                self.assertEqual(r['fresh_baseline_verification']['sha256'],m.sha_bytes(b[2]))
    def test_anchor_differs_is_not_reversal(self):
        for model,pairs in [('T',[(18,5)]),('P',[(50,18),(18,5)])]:
            rows=m.baseline(model,*stored(model))
            self.assertEqual([(r['A'],r['B']) for r in rows if r['current_status']=='source_order_absent_at_alternative_anchor'],pairs)
    def test_corrupt_fresh_count_rejected(self):
        b=stored('T');v=json.loads(b[2]);v['adjacent_results'][-1]['attained_A']+=1
        with self.assertRaises(ValueError):m.baseline('T',b[0],b[1],json.dumps(v).encode())
    def test_corrupt_reference_bound_rejected_if_classification_changes(self):
        b=stored('P');x=json.loads(b[0]);x[-1]['upper_B_minus_A']=-1
        with self.assertRaises(ValueError):m.baseline('P',json.dumps(x).encode(),*b[1:])
    def test_corrupt_reference_witness_rejected(self):
        b=stored('T');x=json.loads(b[1]);x[-1]['witnesses'][0]['A']+=1
        with self.assertRaises(ValueError):m.baseline('T',b[0],json.dumps(x).encode(),b[2])
    def test_missing_or_reordered_rows_rejected(self):
        for edit in (lambda x:x.pop(),lambda x:x.reverse()):
            b=stored('P');x=json.loads(b[0]);edit(x)
            with self.assertRaises(ValueError):m.baseline('P',json.dumps(x).encode(),*b[1:])
    def resource_fixture(self):
        # Stored verified totals feed a pure evidence-binding fixture only.
        # The synthetic certificate bytes are NOT a raw scientific certificate.
        v=json.loads((ROOT/'science/tp_remaining_order/validation/VERIFICATION.json').read_text())
        cb=b'unit-test-only synthetic binder fixture; not scientific graph evidence'
        s={'analysis_id':'tp_remaining_order_5_63_six_resource_v1',
           'target':{'A':5,'B':63,'objective':'H_all6-H_DEV_MER'},
           'input_count':103,'model_graph_rows':200,'subset_bound_count':12600,
           'resource_classes':['DEV','REP','MER','REVIEW','ISSUE_COMMENT','PULL_COMMENT'],
           'models':{model:{**totals,'sharpness_claimed':False,'minimum_budget_claimed':False,
                           'family_expansion_permitted':False,'status':'STRICT_ORDER_BOUND_PENDING_AUDIT' if model=='T' else 'UNKNOWN'}
                     for model,totals in v['totals'].items()},'certificate_sha256':m.sha_bytes(cb)}
        v['certificate_sha256']=m.sha_bytes(cb)
        return s,v,cb
    def bind(self,model,before,s,v,cb):
        sb=json.dumps(s).encode();v=deepcopy(v);v['summary_sha256']=m.sha_bytes(sb);vb=json.dumps(v).encode()
        return m.promote(model,before,s,v,sb,vb,cb)
    def test_only_target_bound_changes_other_eight_and_all_witnesses_preserved(self):
        for model in 'TP':
            before=m.baseline(model,*stored(model));saved=deepcopy(before);s,v,cb=self.resource_fixture()
            after=self.bind(model,before,s,v,cb)
            self.assertEqual(before,saved)
            self.assertEqual(before[:-1],after[:-1])
            self.assertEqual([r['legacy'] for r in before],[r['legacy'] for r in after])
            self.assertEqual([r['current_witness'] for r in before],[r['current_witness'] for r in after])
            self.assertEqual([tuple(r[k] for k in ('attained_A','attained_B','budget')) for r in before],
                             [tuple(r[k] for k in ('attained_A','attained_B','budget')) for r in after])
    def test_T_certified_P_UNKNOWN_not_reversal(self):
        for model,upper,status,counts in [('T',-93,'strict_order_certified',(442,196,50)),('P',10,'unresolved',(428,230,58))]:
            before=m.baseline(model,*stored(model));s,v,cb=self.resource_fixture();after=self.bind(model,before,s,v,cb)
            r=after[-1];self.assertEqual(r['current_status'],status);self.assertEqual(r['upper_B_minus_A'],upper)
            self.assertEqual(tuple(r[k] for k in ('attained_A','attained_B','budget')),counts)
            self.assertFalse(r['resource_result_is_reversal_witness']);self.assertFalse(r['exact_endpoint_claimed'])
            if model=='P':self.assertIsNone(r['decisive_evidence'])
    def test_false_P_certification_rejected_with_outer_hash_rebound(self):
        s,v,cb=self.resource_fixture();v['model_status']['P']='CERTIFIED_STRICT_NONREVERSAL'
        with self.assertRaises(ValueError):self.bind('P',m.baseline('P',*stored('P')),s,v,cb)
    def test_changed_bound_even_with_matching_totals_rejected(self):
        s,v,cb=self.resource_fixture();s['models']['T']['full_domain_F_upper']=-94;v['totals']['T']['full_domain_F_upper']=-94
        with self.assertRaises(ValueError):self.bind('T',m.baseline('T',*stored('T')),s,v,cb)
    def test_wrong_certificate_hash_rejected(self):
        s,v,cb=self.resource_fixture()
        with self.assertRaises(ValueError):self.bind('T',m.baseline('T',*stored('T')),s,v,cb+b'changed')
    def test_runner_stage_order_and_no_static_seed_consumer(self):
        s=(ROOT/'reproduce.py').read_text()
        sequence=['current_rank_promotion','tp_remaining_order_build','tp_remaining_order_verify','tp_current_rank_promotion','current_rank_figure']
        positions=[s.index("step('"+x+"'") for x in sequence];self.assertEqual(positions,sorted(positions))
        self.assertEqual(s.count("step('"),20)
        self.assertIn("for model in 'RTP':shutil.copy2(out/f'ranking/CURRENT_{model}_ADJACENT_NINE.json'",s)
        figure=(ROOT/'figures/render_rank_figure.py').read_text()
        self.assertIn("input_file(run,f'ranking/CURRENT_{m}_ADJACENT_NINE.json')",figure)
        self.assertNotIn("if row['A']==2",figure)
        self.assertNotIn("BASE/(m+'_ADJACENT_NINE.json')",figure)

if __name__=='__main__':unittest.main(verbosity=2)

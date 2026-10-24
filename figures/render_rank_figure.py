#!/usr/bin/env python3
"""Current ranking matrix and exact808-object fourth/fifth counterexample."""
from pathlib import Path
import argparse,json
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from collections import Counter
import hashlib

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def input_file(run,rel):
 p=run/rel;assert p.resolve(strict=True).is_relative_to(run) and p.is_file();return p
def load_current(run):
 paths={m:input_file(run,f'ranking/CURRENT_{m}_ADJACENT_NINE.json') for m in 'RTP'}
 data={m:json.loads(p.read_text()) for m,p in paths.items()}
 pair_order=[(32,2),(2,16),(16,48),(48,34),(34,1),(1,50),(50,18),(18,5),(5,63)]
 for model,rows in data.items():
  assert [(r['A'],r['B']) for r in rows]==pair_order
  assert all(r['status']==r['current_status'] for r in rows)
 assert data['T'][-1]['current_status']=='strict_order_certified' and data['T'][-1]['upper_B_minus_A']==-93
 assert data['P'][-1]['current_status']=='unresolved' and data['P'][-1]['upper_B_minus_A']==10
 rp=json.loads(input_file(run,'ranking/RESOURCE_PROMOTION.json').read_text())
 tp=json.loads(input_file(run,'ranking/TP_RESOURCE_PROMOTION.json').read_text())
 assert rp['status']==tp['status']=='passed'
 assert rp['current_summary_sha256']==sha(paths['R'])==tp['R_summary_unchanged_sha256']
 assert all(tp['summary_hashes'][f'CURRENT_{m}_ADJACENT_NINE.json']==sha(paths[m]) for m in 'TP')
 return data,{m:{'root':'run','path':p.relative_to(run).as_posix(),'sha256':sha(p)} for m,p in paths.items()}

ap=argparse.ArgumentParser(description=__doc__)
ap.add_argument('--run-root',type=Path,required=True);ap.add_argument('--out',type=Path,required=True);a=ap.parse_args()
if not __debug__:ap.error('Assertions required; do not run with -O')
run=a.run_root.resolve();given_out=a.out;a.out=a.out.resolve()
assert not a.out.exists() and not given_out.is_symlink() and a.out.is_relative_to(run),'New output inside run root required'
wpath=input_file(run,'canonical/runtime/CANONICAL_QUOTA_CONSTRUCTION.json')
w=json.loads(wpath.read_text());nh={int(k):v for k,v in w['final_histogram'].items()}
assert w['counts']=={'base_role1':632,'base_role4':90,'base_role8':14,'base_issue':18,'extension_issue':54}
assert (nh[48],nh[34])==(1164,1165)
data,ranking_sources=load_current(run)
a.out.mkdir(parents=True)
names={32:'CHE',2:'REP',16:'COM',48:'COM-CHE',34:'REP-CHE',1:'DEV',50:'REP-COM-CHE',18:'REP-COM',5:'DEV-MER',63:'All six roles'}
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':8,'pdf.fonttype':42});fig=plt.figure(figsize=(7.2,3.08));ax=fig.add_axes([.015,.10,.735,.70]);ax.set_xlim(0,1);ax.set_ylim(-.7,9.25);ax.axis('off')
col={'strict_order_certified':'#217651','reversal_attained':'#af5519','unresolved':'#697581','source_order_absent_at_alternative_anchor':'#7759a3'};lab={'strict_order_certified':'Preserved','reversal_attained':'Reversal found','unresolved':'Unresolved','source_order_absent_at_alternative_anchor':'Anchor differs'}
for i,row in enumerate(data['R']):
 y=8-i;ax.text(0,y,f'{names[row["A"]]} > {names[row["B"]]}',va='center',fontsize=7.6)
 for j,m in enumerate('RTP'):
  rr=data[m][i];s=rr['current_status'];ax.text(.495+j*.169,y,lab[s],va='center',fontsize=6.35,color=col[s])
for j,m in enumerate('RTP'):ax.text(.495+j*.169,9.0,m,fontweight='bold',fontsize=8.5)
fig.text(.019,.858,'(a) Original adjacent top-ten relations',fontweight='bold',fontsize=9)
right=fig.add_axes([.785,.19,.205,.57]);right.axis('off');right.text(.0,.95,'Configuration',fontsize=6.7);right.text(.94,.95,'Count (rank)',ha='right',fontsize=6.7)
right.text(0,.77,'Anchor',fontweight='bold',fontsize=7.4)
right.text(0,.62,'COM-CHE',fontsize=7);right.text(.94,.62,'1,900 (4th)',ha='right',fontsize=7)
right.text(0,.48,'REP-CHE',fontsize=7);right.text(.94,.48,'1,093 (5th)',ha='right',fontsize=7)
right.text(0,.27,'One completion',fontweight='bold',fontsize=7.4)
right.text(0,.12,'REP-CHE',fontsize=7,color='#af5519');right.text(.94,.12,'1,165 (4th)',ha='right',fontsize=7,color='#af5519')
right.text(0,-.02,'COM-CHE',fontsize=7,color='#217651');right.text(.94,-.02,'1,164 (5th)',ha='right',fontsize=7,color='#217651')
fig.text(.777,.858,'(b) R prefix boundary',fontweight='bold',fontsize=9);fig.text(.785,.11,'808 objects; gap = 1',fontsize=7)
fig.text(.02,.022,'Anchor differs: the original relation is already absent under that interpretation',fontsize=7.2,color='#7759a3')
fig.text(.02,.95,'Longest prefix guaranteed uniformly in R, T and P: CHE > REP > COM',fontsize=9.1,color='#174f38',fontweight='bold')
fig.savefig(a.out/'published_rank_guarantees.pdf',bbox_inches='tight',pad_inches=.03);fig.savefig(a.out/'published_rank_guarantees.png',dpi=220,bbox_inches='tight',pad_inches=.03)
(a.out/'FIGURE_DATA.json').write_text(json.dumps({
 'certificate':{'root':'run','path':wpath.relative_to(run).as_posix(),'sha256':sha(wpath)},
 'ranking_sources':ranking_sources,
 'reporting_status_matrix':[{'A':r['A'],'B':r['B'],**{m:data[m][i]['current_status'] for m in 'RTP'}} for i,r in enumerate(data['R'])],
 'status_counts':{m:dict(Counter(r['current_status'] for r in rows)) for m,rows in data.items()},
 'fresh_current_summaries_only':True,'static_seed_or_hardcoded_status_override_used':False,
 'construction_counts':w['counts'],'right_panel':{'anchor':{'COM_CHE':1900,'REP_CHE':1093},'completion':{'COM_CHE':nh[48],'REP_CHE':nh[34]},'budget':808}},indent=2)+'\n')

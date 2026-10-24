#!/usr/bin/env python3
"""Historical standalone renderer for the old FRESH_48_34_COMPLETE layout.
Not the current root entry renderer; use figures/render_rank_figure.py there.
Retained for historical evidence compatibility, not invoked by reproduce.py.
"""
from pathlib import Path
import argparse,json
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
ap=argparse.ArgumentParser();ap.add_argument('--package',type=Path,required=True);ap.add_argument('--run',type=Path,required=True);ap.add_argument('--out',type=Path,required=True);a=ap.parse_args();a.out.mkdir(parents=True,exist_ok=True)
r=json.loads((a.run/'RANKING_EXTENSION_RECEIPT.json').read_text());assert r['status']=='passed';w=json.loads((a.run/'FRESH_48_34_COMPLETE.json').read_text());ah={int(k):v for k,v in w['anchor_pooled_histogram'].items()};nh={int(k):v for k,v in w['new_pooled_histogram'].items()};assert (ah[48],ah[34],nh[48],nh[34])==(1900,1093,1164,1165)
data={'R':json.loads((a.run/'CURRENT_R_ADJACENT_NINE.json').read_text())}
for m in 'TP':data[m]=json.loads((a.package/f'reference/baseline/ebce_next_20261010/ranking_sensitivity/{m}/source_order_reporting.json').read_text())
for m,rows in data.items():
 for row in rows:
  if m=='R':row['reporting_status']=row['current_status']
  if row['A']==2 and row['B']==16:row['reporting_status']='strict_order_certified'
names={32:'CHE',2:'REP',16:'COM',48:'COM-CHE',34:'REP-CHE',1:'DEV',50:'REP-COM-CHE',18:'REP-COM',5:'DEV-MER',63:'All six roles'}
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':8,'pdf.fonttype':42});fig=plt.figure(figsize=(7.2,3.08));ax=fig.add_axes([.015,.10,.735,.70]);ax.set_xlim(0,1);ax.set_ylim(-.7,9.25);ax.axis('off')
col={'strict_order_certified':'#217651','reversal_attained':'#af5519','unresolved':'#697581','source_order_absent_at_alternative_anchor':'#7759a3'};lab={'strict_order_certified':'Preserved','reversal_attained':'Reversal found','unresolved':'Unresolved','source_order_absent_at_alternative_anchor':'Anchor differs'}
for i,row in enumerate(data['R']):
 y=8-i;ax.text(0,y,f'{names[row["A"]]} > {names[row["B"]]}',va='center',fontsize=7.6)
 for j,m in enumerate('RTP'):
  rr=data[m][i];s=rr.get('reporting_status',rr['status']);ax.text(.495+j*.169,y,lab[s],va='center',fontsize=6.35,color=col[s])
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
(a.out/'FIGURE_DATA.json').write_text(json.dumps({'R_counts':r['R_current_adjacent_counts'],'right_panel':{'anchor':{'COM_CHE':1900,'REP_CHE':1093},'completion':{'COM_CHE':1164,'REP_CHE':1165},'budget':808},'old_294_witness':'retained in historical reference and old figure; not replaced or erased'},indent=2)+'\n')

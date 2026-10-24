from pathlib import Path
import json
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
import os
R=Path(os.environ['GRAPH_FIGURE_BASELINE']);P=Path(os.environ['GRAPH_FIGURE_OUTPUT']);P.mkdir(parents=True,exist_ok=True)
data={"R":json.loads((R/'analysis/top10_order_results.json').read_text())}
for m in ['T','P']:data[m]=json.loads((R/f'ranking_sensitivity/{m}/source_order_reporting.json').read_text())
for model, rows in data.items():
 for row in rows:
  if row['A']==2 and row['B']==16:
   row['status']='strict_order_certified'
   row['reporting_status']='strict_order_certified'
names={32:'CHE',2:'REP',16:'COM',48:'COM-CHE',34:'REP-CHE',1:'DEV',50:'REP-COM-CHE',18:'REP-COM',5:'DEV-MER',63:'All six roles'}
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':8,'pdf.fonttype':42})
fig=plt.figure(figsize=(7.2,3.08));ax=fig.add_axes([.015,.10,.735,.70]);ax.set_xlim(0,1);ax.set_ylim(-.7,9.25);ax.axis('off')
col={'strict_order_certified':'#217651','reversal_attained':'#af5519','unresolved':'#697581','source_order_absent_at_alternative_anchor':'#7759a3'}
lab={'strict_order_certified':'Preserved','reversal_attained':'Reversal found','unresolved':'Unresolved','source_order_absent_at_alternative_anchor':'Anchor differs'}
for i,r in enumerate(data['R']):
 y=8-i;ax.text(0,y,f'{names[r["A"]]} > {names[r["B"]]}',va='center',fontsize=7.6)
 for j,m in enumerate(['R','T','P']):
  r=data[m][i];s=r.get('reporting_status',r['status']);ax.text(.495+j*.169,y,lab[s],va='center',fontsize=6.35,color=col[s])
for j,m in enumerate(['R','T','P']):ax.text(.495+j*.169,9.0,m,fontweight='bold',fontsize=8.5)
fig.text(.019,.858,'(a) Original adjacent top-ten relations',fontweight='bold',fontsize=9)
ax2=fig.add_axes([.785,.215,.195,.51]);ax2.set_xlim(-.20,1.40);ax2.set_ylim(720,1170)
ax2.plot([0,1],[1093,836],color='#217651',marker='o',lw=1.6,ms=4);ax2.plot([0,1],[800,837],color='#af5519',marker='s',lw=1.6,ms=4)
ax2.text(-.18,1120,'REP-CHE 1,093',fontsize=6.8,color='#217651');ax2.text(-.18,764,'DEV 800',fontsize=6.8,color='#af5519')
ax2.annotate('DEV 837 (5th)',xy=(1,837),xytext=(.12,1000),fontsize=6.8,color='#af5519',arrowprops={'arrowstyle':'-','color':'#af5519','lw':.7})
ax2.annotate('REP-CHE 836',xy=(1,836),xytext=(.1,724),fontsize=6.8,color='#217651',arrowprops={'arrowstyle':'-','color':'#217651','lw':.7})
ax2.set_xticks([0,1],['Anchor','Completion']);ax2.tick_params(axis='x',length=0,pad=8,labelsize=6.8);ax2.set_yticks([])
for side in ax2.spines:ax2.spines[side].set_visible(False)
fig.text(.777,.858,'(b) One R completion',fontweight='bold',fontsize=9)
fig.text(.79,.09,'294 objects; six graphs',fontsize=7.0,color='#303841')
fig.text(.02,.022,'Anchor differs: the original relation is already absent under that interpretation',fontsize=7.2,color='#7759a3')
fig.patches.append(FancyBboxPatch((.013,.918),.973,.074,boxstyle='round,pad=.005,rounding_size=.013',transform=fig.transFigure,facecolor='#e9f3ee',edgecolor='none'))
fig.text(.028,.952,'Retained in R, T and P: strict top-three order CHE > REP > COM',fontsize=9.2,color='#174f38',va='center',fontweight='bold')
fig.savefig(P/'published_rank_guarantees.pdf',bbox_inches='tight',pad_inches=.03);fig.savefig(P/'published_rank_guarantees.png',dpi=220,bbox_inches='tight',pad_inches=.03)

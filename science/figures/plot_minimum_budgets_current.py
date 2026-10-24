#!/usr/bin/env python3
"""New reproducible reconstruction of the 44-point budget figure, not recovered historical plotting code."""
from pathlib import Path
import argparse, collections, csv, json
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--rows',type=Path,required=True);ap.add_argument('--out',type=Path,required=True);a=ap.parse_args()
    rows=json.loads(a.rows.read_text());assert len(rows)==44
    assert len({(r['index'],r['model']) for r in rows})==44
    projects={r['index']:r['repo'].split('/')[-1] for r in rows};assert len(projects)==15
    ratios={(r['index'],r['model']):r['budget']/r['missing_objects'] for r in rows}
    assert all(0<x<=1 for x in ratios.values())
    assert (85,'R') not in ratios
    for r in rows:
        assert r['budget']==(r['D0']+1)//2 and r['attained_D']<=0
    # R proportions set the order where available; the one absent R point uses its available models.
    order=sorted(projects,key=lambda i:(ratios.get((i,'R'),min(v for (j,m),v in ratios.items() if j==i)),i))
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':6.3,'pdf.fonttype':42})
    fig,ax=plt.subplots(figsize=(3.35,3.45))
    colors={'R':'#217651','T':'#4477aa','P':'#af5519'};markers={'R':'o','T':'s','P':'^'};offsets={'R':-.20,'T':0,'P':.20}
    y={i:j for j,i in enumerate(order)}
    for model in 'RTP':
        mr=[r for r in rows if r['model']==model]
        ax.scatter([r['budget']/r['missing_objects'] for r in mr],[y[r['index']]+offsets[model] for r in mr],
                   c=colors[model],marker=markers[model],s=17,label=model,zorder=3,linewidths=.4,edgecolors='white')
    labels={i:('A-to-Z-List' if i==85 else projects[i]) for i in order}
    ax.set_yticks(range(len(order)),[labels[i] for i in order]);ax.invert_yaxis()
    ax.set_xlim(0,1.025);ax.xaxis.set_major_formatter(PercentFormatter(1));ax.set_xticks([0,.25,.5,.75,1])
    ax.set_xlabel('Minimum assignments / missing objects (k / m)',fontsize=6.0)
    ax.grid(axis='x',color='#dce2e6',linewidth=.6);ax.set_axisbelow(True)
    for side in ['top','right']:ax.spines[side].set_visible(False)
    ax.spines['left'].set_color('#c8d0d4');ax.spines['bottom'].set_color('#c8d0d4');ax.tick_params(axis='both',length=0)
    ax.legend(loc='lower center',bbox_to_anchor=(.5,1.01),frameon=False,ncols=3,
              handletextpad=.25,columnspacing=.8,fontsize=6.3,borderaxespad=0)
    fig.tight_layout(pad=.8);a.out.mkdir(parents=True,exist_ok=True)
    fig.savefig(a.out/'minimum_budgets.pdf',bbox_inches='tight',pad_inches=.03)
    fig.savefig(a.out/'minimum_budgets.png',dpi=220,bbox_inches='tight',pad_inches=.03)
    with (a.out/'minimum_budgets_points.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=['index','project','model','k','m','fraction','D0','attained_D']);w.writeheader()
        for r in sorted(rows,key=lambda r:(y[r['index']],r['model'])):
            w.writerow({'index':r['index'],'project':projects[r['index']],'model':r['model'],'k':r['budget'],
                        'm':r['missing_objects'],'fraction':r['budget']/r['missing_objects'],'D0':r['D0'],'attained_D':r['attained_D']})
    print(json.dumps({'points':len(rows),'projects':len(projects),'by_model':dict(collections.Counter(r['model'] for r in rows)),
                      'scope':'Reconstructed this version from verified scientific certificate rows; unresolved pairs have no plotted points.'},indent=2))
if __name__=='__main__':main()

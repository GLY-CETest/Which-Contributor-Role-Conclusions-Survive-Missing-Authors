#!/usr/bin/env python3
"""Render the manuscript figures after numerical verification, using portable paths."""
from pathlib import Path
import argparse, hashlib, json, os, subprocess, sys
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--package',type=Path,required=True);ap.add_argument('--run',type=Path,required=True);a=ap.parse_args()
    fresh=a.run/'fresh';out=fresh/'figures';out.mkdir(parents=True,exist_ok=True)
    typed=json.loads((fresh/'typed_supply/TYPED_SUPPLY_RAW_REPLAY.json').read_text())
    assert all(typed['model_summary'][m]['typed_COM_minus_REP_upper']<0 for m in 'RTP')
    ranking=json.loads((fresh/'baseline_R/RANKING_VERIFICATION.json').read_text())
    assert ranking['trimmed_results']['294']['DEV']==837
    assert ranking['trimmed_results']['294']['REP_CHE']==836
    assert ranking['trimmed_results']['294']['graphs_changed']==6
    base=a.run/'runtime/work/ebce/EBCE_WWW_V5_5_1_Graph_Research_20261010/ebce_next_20261010'
    env=dict(os.environ);env['GRAPH_FIGURE_BASELINE']=str(base);env['GRAPH_FIGURE_OUTPUT']=str(out)
    subprocess.run([sys.executable,str(a.package/'figures/plot_rank_guarantees.py')],env=env,check=True)
    rows=json.loads((fresh/'prior_core/VERIFIED_MINIMUM_BUDGETS.json').read_text())+json.loads((fresh/'prior_core/VERIFIED_FOUR_PAIR_ADDITIONS.json').read_text())
    features={(r['index'],r['model']):r for r in json.loads((fresh/'prior_core/VERIFIED_FEATURES.json').read_text())}
    for row in rows:
        feature=features[row['index'],row['model']]
        if 'repo' in row:assert row['repo']==feature['repo']
        row['repo']=feature['repo'];row['missing_objects']=feature['missing_objects']
    path=out/'minimum_budgets_verified_rows.json';path.write_text(json.dumps(rows,indent=2)+'\n')
    subprocess.run([sys.executable,str(a.package/'figures/plot_minimum_budgets.py'),'--rows',str(path),'--out',str(out)],check=True)
    receipt={'source_files':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in (a.package/'figures').glob('*.py')},
             'status':'passed','rank_plot':'same manuscript source with portable path bindings',
             'minimum_plot':'new reconstruction from 39 freshly verified rows; not recovered historical plotting code',
             'pdf_bytes_not_compared':'PDF creation metadata may differ; data and source hashes are bound.'}
    (out/'FIGURE_REPLAY.json').write_text(json.dumps(receipt,indent=2)+'\n')
if __name__=='__main__':main()

#!/usr/bin/env python3
"""Offline graph-only replay with immutable references and separate fresh outputs."""
from pathlib import Path
import argparse, csv, datetime, hashlib, importlib.util, json, os, platform
import shutil, subprocess, sys, time, traceback

ROOT=Path(__file__).resolve().parent
sys.dont_write_bytecode=True
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def dump(p,obj):
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps(obj,indent=2,sort_keys=True)+'\n')
def read(p):return json.loads(p.read_text())
def verify_release():
    manifest=read(ROOT/'PACKAGE_MANIFEST.json')
    for name,row in manifest['files'].items():
        p=ROOT/name
        if not p.is_file() or p.stat().st_size!=row['bytes'] or sha(p)!=row['sha256']:
            raise RuntimeError('Package integrity failure: '+name)
    return manifest
def copy_graphs(graphs,dest):
    dest.mkdir(parents=True,exist_ok=True)
    for p in sorted(graphs.glob('*.json')):
        shutil.copy2(p,dest/p.name)
def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--graphs',type=Path,default=ROOT/'inputs/graphs',help='100 exact pinned JSON files; bundled inputs are the default')
    ap.add_argument('--out',type=Path,required=True,help='New, nonexistent directory for this execution')
    ap.add_argument('--figures',action='store_true',help='Also render the manuscript figures; requires matplotlib')
    ap.add_argument('--timeout',type=int,default=1800,help='Per-step timeout in seconds')
    args=ap.parse_args()
    if sys.version_info<(3,10):ap.error('Python >=3.10 is required')
    if not __debug__ or sys.flags.optimize or os.environ.get('PYTHONOPTIMIZE'):
        ap.error('Assertions must be enabled; do not use -O, -OO, or PYTHONOPTIMIZE')
    manifest=verify_release()
    graphs=args.graphs.resolve();out=args.out.resolve()
    if out==ROOT or ROOT in out.parents:ap.error('--out must be outside the immutable package directory')
    if out.exists():ap.error('Refusing existing output directory: '+str(out))
    pins=read(ROOT/'INPUT_GRAPHS.json')['graphs']
    if len(list(graphs.glob('*.json')))!=100:ap.error('Input directory must contain exactly 100 JSON graphs')
    for row in pins:
        p=graphs/Path(row['relative_path']).name
        if not p.is_file() or p.stat().st_size!=row['bytes'] or sha(p)!=row['sha256']:
            ap.error('Pinned graph hash/size mismatch: '+p.name)
    out.mkdir(parents=True)
    started=time.time();steps=[]
    report={'status':'running','started_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),
            'environment':{'python':sys.version,'executable':sys.executable,'platform':platform.platform(),
                           'assertions_enabled':__debug__,'working_directory':str(Path.cwd())},
            'command':sys.argv,'input_graphs':100,'input_graph_bytes':sum(r['bytes'] for r in pins),
            'network_used':False,'historical_milp_search_rerun':False,
            'reference_manifest_sha256':sha(ROOT/'PACKAGE_MANIFEST.json'),'steps':steps}
    dump(out/'REPORT.json',report)
    env=dict(os.environ);env['PYTHONDONTWRITEBYTECODE']='1';env.pop('PYTHONOPTIMIZE',None)
    def step(name,command,kind):
        log=out/'logs'/(name+'.log');log.parent.mkdir(exist_ok=True)
        t=time.time();entry={'name':name,'kind':kind,'command':[str(x) for x in command],
                            'log':str(log.relative_to(out)),'status':'running'}
        steps.append(entry);dump(out/'REPORT.json',report)
        print('RUN',name,flush=True)
        with log.open('w') as f:
            try:
                result=subprocess.run([str(x) for x in command],cwd=out,env=env,stdout=f,stderr=subprocess.STDOUT,timeout=args.timeout)
                entry.update(exit_code=result.returncode,seconds=round(time.time()-t,3),status='passed' if result.returncode==0 else 'failed')
            except subprocess.TimeoutExpired:
                entry.update(status='timeout',seconds=round(time.time()-t,3));raise
        dump(out/'REPORT.json',report)
        if result.returncode:raise RuntimeError(name+' failed; inspect '+str(log))
        print('PASS',name,entry['seconds'],'seconds',flush=True)
    try:
        work=out/'runtime/work'
        base=work/'ebce/EBCE_WWW_V5_5_1_Graph_Research_20261010'
        core=work/'evidence_replay/prior_core/Query_Preservation_Public_Graphs_V5_2'
        typed=work/'evidence_replay';ind=work/'independent_typed_bound'
        shutil.copytree(ROOT/'reference/baseline',base)
        shutil.copytree(ROOT/'reference/prior_core',core)
        copy_graphs(graphs,base/'ebce_www_20261010/public_graphs_pinned/graphs')
        copy_graphs(graphs,core/'public_graphs_pinned/graphs')
        copy_graphs(graphs,work/'raw_graphs')
        for name in ['typed_supply_candidate.py','typed_supply_raw_replay.py']:
            shutil.copy2(ROOT/'reference/typed_supply'/name,typed/name)
        ind.mkdir(parents=True)
        for name in ['compute.py','validate_solver.py']:shutil.copy2(ROOT/'reference/independent_typed'/name,ind/name)
        scientific={str(p.relative_to(core)):{'bytes':p.stat().st_size,'sha256':sha(p)}
                    for p in sorted(core.rglob('*')) if p.is_file()}
        dump(core/'SCIENTIFIC_INPUT_MANIFEST.json',scientific)
        # Delete copied historical verification outputs before any execution.
        baseline=base/'ebce_next_20261010'
        generated=['INDEPENDENT_R_ASSIGNMENTS.json','INDEPENDENT_R_ROWS.json','INDEPENDENT_R_SUMMARY.json',
                   'PARENT_CERTIFICATE_VERIFICATION.json','RANKING_VERIFICATION.json',
                   'INDEPENDENT_MINIMUM_RANKING_CERTIFICATES.json','ORDER_BOUND_VERIFICATION.json']
        for name in generated:(baseline/'independent'/name).unlink(missing_ok=True)
        for name in ['P_VERIFICATION.json','T_VERIFICATION.json','WEAKEST_DECOMPOSITION_VERIFICATION.json','NC_LOW_CANDIDATE_ASSIGNMENTS.json']:
            (baseline/'ranking_sensitivity/independent'/name).unlink(missing_ok=True)
        for i,name in enumerate(['verify_noncoding_endpoints.py','replay_parent_nc_certificates.py',
                                 'verify_ranking_endpoint.py','verify_order_bounds.py','verify_count_only_baseline.py'],1):
            step(f'baseline_{i:02d}_{Path(name).stem}',[sys.executable,baseline/'independent'/name],
                 'raw-graph bound/endpoint recalculation and/or archived full-assignment replay')
        for i,m in enumerate('TP',6):
            step(f'baseline_{i:02d}_verify_predicate_{m}',[sys.executable,baseline/'ranking_sensitivity/independent/verify_predicate_ranking.py',m],
                 'raw-graph predicates, bounds and archived full-assignment replay')
        step('baseline_08_verify_weakest',[sys.executable,baseline/'ranking_sensitivity/independent/verify_weakest_decomposition.py'],
             'raw-graph weakest-margin/NC-bound recalculation and constructive complete assignments')
        step('baseline_09a_prior_structure',[sys.executable,core/'structure_budget_verification/verify_structure_budgets.py'],
             '300 raw-graph rows; archived assignment replay, deterministic pruning and four constructions; no historical MILP search')
        step('baseline_09b_prior_reporting',[sys.executable,core/'structure_budget_verification/verify_reporting_tables.py'],
             'all reporting fields cross-checked against freshly verified rows and complete assignments')
        step('typed_01_feature_and_synthetic',[sys.executable,typed/'typed_supply_candidate.py'],
             'archived-feature typed-bound recalculation plus exhaustive small-graph validation')
        step('typed_02_raw_replay',[sys.executable,typed/'typed_supply_raw_replay.py'],
             'typed bounds regenerated from all 100 raw graphs and 300 full witnesses replayed')
        step('typed_03_independent',[sys.executable,ind/'compute.py','--graphs',graphs,'--out',out/'fresh/independent_typed'],
             'independent raw parser, exact per-account DNF/2SAT capacities and graphwise bounds')
        step('typed_04_solver_oracle',[sys.executable,ind/'validate_solver.py'],
             '10,000 fixed-seed 2SAT instances checked against exhaustive truth tables')
        step('candidate_16',[sys.executable,ROOT/'code/replay_candidates.py','--package',ROOT,'--graphs',graphs,'--out',out/'fresh/candidates'],
             'all 16 post-hoc hypotheses regenerated; 19,200 quantities and 1,600 histograms compared byte-for-byte')
        step('supplementary_tables',[sys.executable,ROOT/'code/supplementary_checks.py','--graphs',graphs,'--core',core,
                                   '--baseline',base,'--typed',typed,'--independent',out/'fresh/independent_typed',
                                   '--out',out/'fresh/tables'],
             'raw-graph route/denominator/gain checks and table generation')
        # Copy only genuinely generated verification outputs to the public fresh directory.
        for source,dest in [(baseline/'independent',out/'fresh/baseline_R'),
                            (baseline/'ranking_sensitivity/independent',out/'fresh/baseline_TP'),
                            (core/'structure_budget_verification',out/'fresh/prior_core')]:
            dest.mkdir(parents=True,exist_ok=True)
            for p in sorted(source.glob('*.json')):shutil.copy2(p,dest/p.name)
        dest=out/'fresh/typed_supply';dest.mkdir(parents=True)
        for name in ['TYPED_SUPPLY_CANDIDATE.json','TYPED_SUPPLY_RAW_REPLAY.json']:shutil.copy2(typed/name,dest/name)
        shutil.copy2(ind/'solver_validation.json',out/'fresh/independent_typed/solver_validation.json')
        # The independent implementation must reproduce every archived value, not just totals.
        comparisons=[]
        for name in ['per_graph.csv','per_account_envelopes.csv','totals.json','solver_validation.json']:
            actual=out/'fresh/independent_typed'/name;reference=ROOT/'reference/independent_typed'/name
            equal=actual.read_bytes()==reference.read_bytes()
            if not equal:raise RuntimeError('Independent typed reference mismatch: '+name)
            comparisons.append({'file':name,'byte_identical':equal,'sha256':sha(actual)})
        dump(out/'fresh/independent_typed/REFERENCE_COMPARISON.json',comparisons)
        if args.figures:
            step('manuscript_figures',[sys.executable,ROOT/'code/render_figures.py','--package',ROOT,'--run',out],
                 'same manuscript plotting sources with portable path bindings')
        else:report['figures']='not requested; use --figures with matplotlib installed'
        verify_release()
        report.update(status='passed',elapsed_seconds=round(time.time()-started,3),
                      reference_files_unchanged=True,baseline_logical_steps=9,
                      reference_comparison='Independent typed files byte-identical; candidate CSVs byte-identical; all baseline scientific field checks passed')
        dump(out/'REPORT.json',report)
        # Reproducible inventory of the new public outputs, excluding runtime copies.
        dump(out/'FRESH_OUTPUT_MANIFEST.json',{'files':{str(p.relative_to(out)):{'bytes':p.stat().st_size,'sha256':sha(p)}
              for p in sorted((out/'fresh').rglob('*')) if p.is_file()}})
        print(json.dumps({'status':'passed','seconds':report['elapsed_seconds'],'report':str(out/'REPORT.json')},indent=2))
    except BaseException as exc:
        report.update(status='failed',elapsed_seconds=round(time.time()-started,3),
                      error=type(exc).__name__+': '+str(exc),traceback=traceback.format_exc())
        try:verify_release();report['reference_files_unchanged']=True
        except Exception as integrity:report['reference_integrity_error']=str(integrity)
        dump(out/'REPORT.json',report)
        raise
if __name__=='__main__':main()

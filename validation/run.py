#!/usr/bin/env python3
"""Reconstructed validation implementation; Python 3.10+, standard library only.
Not the original checker bytes. Reads frozen inputs; writes only --out.
"""
from pathlib import Path
from collections import defaultdict, Counter
import argparse, hashlib, itertools, json, time, sys
OWN={'ISSUE':2,'PULL':1,'REVIEW':8}; ELIG=set(OWN)|{'COMMENT','COMMIT'}
KEYS=('nonempty','single','multi','coding_and_noncoding','single_minus_multi','retained_multi','new_multi','retained_coding_and_noncoding','new_coding_and_noncoding')
def digest(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def parse(p):
 g=json.loads(p.read_text())[1]['graphJSON'][1];ad=g['sortedNodeAddresses'];ns={n['index'] for n in g['nodes']}
 def ty(x): return ad[x][3] if ad[x][2]=='USERLIKE' else ad[x][2]
 auth=defaultdict(set);rawauth=defaultdict(set);pa=defaultdict(set);merged=set();ed=[]
 for e in g['edges']:
  s,t,k=e['srcIndex'],e['dstIndex'],e['address'][2]
  if k=='AUTHORS':rawauth[t].add(s)
  if s not in ns or t not in ns:continue
  ed.append((s,t,k))
  if k=='AUTHORS':auth[t].add(s)
  if k=='HAS_PARENT':pa[s].add(t)
  if k=='MERGED_AS' and ty(s)=='PULL':merged.add(t)
 users={u for u in ns if ty(u) in {'USER','BOT'}};missing=tuple(sorted(o for o in ns if ty(o) in ELIG and not rawauth[o]));ms=set(missing)
 fixed=dict.fromkeys(users,0);terms=defaultdict(list)
 def direct(o):return (4 if o in merged else 1) if ty(o)=='COMMIT' else OWN.get(ty(o),0)
 for u,o,k in ed:
  if u not in users:continue
  if k=='AUTHORS':
   fixed[u]|=direct(o)
   if ty(o)=='COMMENT':
    for p0 in pa[o]:
     if ty(p0) not in OWN:continue
     if p0 in ms:terms[u].append((p0,OWN[ty(p0)]))
     else:fixed[u]|=OWN[ty(p0)] if u in auth[p0] else 16
  elif k=='REACTS' and ty(o) in set(OWN)|{'COMMENT'}:
   if o in ms:terms[u].append((o,0))
   elif u not in auth[o]:fixed[u]|=32
 def mask(u,owned):
  q=fixed[u]
  for o,r in terms[u]:
   if r:q|=r if o in owned else 16
   elif o not in owned:q|=32
  for o in owned:
   q|=direct(o)
   if ty(o)=='COMMENT':
    for p0 in pa[o]:
     if ty(p0) not in OWN:continue
     yes=p0 in owned if p0 in ms else u in auth[p0]
     q|=OWN[ty(p0)] if yes else 16
  return q
 base={u:mask(u,set()) for u in users};parentauth=set()
 for o in missing:
  if ty(o)=='COMMENT':
   for p0 in pa[o]:
    if ty(p0) in OWN:parentauth|=auth[p0]&users
 dist={u for u,tt in terms.items() if tt}|parentauth;groups=defaultdict(list)
 for u in sorted(users-dist):groups[base[u]].append(u)
 domain=[-1]+sorted(dist|{u for aa in groups.values() for u in aa[:len(missing)]})
 return dict(users=users,missing=missing,base=base,mask=mask,domain=domain,dist=dist,groups=groups,types=Counter(ty(n) for n in ns),parentauth=parentauth,terms=terms,missing_parent_comments=sum(ty(o)=='COMMENT' and any(p0 in ms and ty(p0) in OWN for p0 in pa[o]) for o in missing),direct=direct)
def metric(q,b):
 n=q.bit_count();mb=b.bit_count()>1;cc=bool(q&13) and bool(q&50);bc=bool(b&13) and bool(b&50)
 return (int(n>0),int(n==1),int(n>1),int(cc),int(n==1)-int(n>1),int(mb and n>1),int(not mb and n>1),int(bc and cc),int(not bc and cc))
def enumerate_ranges(r,domain):
 m=len(r['missing']);base=[sum(metric(q,q)[j] for q in r['base'].values()) for j in range(9)];delta={}
 for u in set(domain)-{-1}:
  b=r['base'][u];bm=metric(b,b)
  for sm in range(1,1<<m):
   owned={o for j,o in enumerate(r['missing']) if sm>>j&1};v=metric(r['mask'](u,owned),b);delta[u,sm]=tuple(v[j]-bm[j] for j in range(9))
 lo=base.copy();hi=base.copy();n=0
 for tup in itertools.product(domain,repeat=m):
  own={}
  for j,u in enumerate(tup):
   if u!=-1:own[u]=own.get(u,0)|(1<<j)
  v=base.copy()
  for u,s in own.items():
   dv=delta[u,s]
   for j in range(9):v[j]+=dv[j]
  for j in range(9):lo[j]=min(lo[j],v[j]);hi[j]=max(hi[j],v[j])
  n+=1
 return n,{k:[lo[j],hi[j]] for j,k in enumerate(KEYS)}
def direct_dp(r):
 """Integer resource DP: at most one action of each new role per recipient.
 Unused supply goes to external; assigning duplicate/already-held roles is unnecessary.
 At each integer resource state keep separate minima/maxima for each objective.
 """
 supply=Counter(r['direct'](o) for o in r['missing']);assert 0 not in supply
 roles=tuple(sorted(supply));caps=tuple(min(supply[b],len(r['users'])) for b in roles)
 zero=(0,)*len(roles);dp={zero:((0,)*9,(0,)*9)}
 for u,b in sorted(r['base'].items()):
  options=[]
  for subset in range(1<<len(roles)):
   cost=tuple(int(bool(subset>>j&1)) for j in range(len(roles)))
   if any(cost[j] and b&role for j,role in enumerate(roles)):continue
   q=b
   for j,role in enumerate(roles):
    if cost[j]:q|=role
   options.append((cost,metric(q,b)))
  nd={}
  for used,(lo,hi) in dp.items():
   for cost,value in options:
    state=tuple(x+y for x,y in zip(used,cost))
    if any(x>cap for x,cap in zip(state,caps)):continue
    low=tuple(x+y for x,y in zip(lo,value));high=tuple(x+y for x,y in zip(hi,value))
    if state in nd:
     a,z=nd[state];low=tuple(min(x,y) for x,y in zip(low,a));high=tuple(max(x,y) for x,y in zip(high,z))
    nd[state]=(low,high)
  dp=nd
 return {k:[min(v[0][j] for v in dp.values()),max(v[1][j] for v in dp.values())] for j,k in enumerate(KEYS)}
def main():
 if sys.version_info < (3,10):raise SystemExit('Python 3.10 or later is required')
 if not __debug__:raise SystemExit('Assertions must be enabled; do not use -O or PYTHONOPTIMIZE')
 ap=argparse.ArgumentParser();ap.add_argument('--out',type=Path,required=True);args=ap.parse_args();out=args.out.resolve();root=Path(__file__).resolve().parents[1]
 if out==root or root in out.parents:raise ValueError('Output must be outside the package root')
 if out.exists():raise FileExistsError('Output must be a new directory; refusing to overwrite previous receipts')
 out.mkdir(parents=True,exist_ok=False);graphs=root/'science/inputs/graphs';results=root/'science/reference/prior_core/coherent_completions/results';rows=[];six=[];direct_rows=[];pop=Counter();inputs={};mc=0
 def save(name,value):(out/name).write_text(json.dumps(value,indent=2)+'\n')
 for p in sorted(graphs.glob('*.json')):
  idx=int(p.name.split('__')[0]);ref=results/f'project_{idx:02}.json';old=json.loads(ref.read_text());r=parse(p);pop.update(r['types']);mc+=r['missing_parent_comments']
  assert digest(p)==old['source_inventory']['source_sha256']
  assert len(r['domain'])**len(r['missing'])==int(old['quotient_assignments'])
  q=old['quotient'];assert len(r['dist'])==q['distinguished_accounts'];assert len(r['groups'])==q['generic_role_mask_classes']
  assert r['parentauth']<=set(r['domain'])
  inputs[str(p.relative_to(root))]=digest(p);inputs[str(ref.relative_to(root))]=digest(ref)
  rows.append(dict(project=idx,accounts=len(r['users']),missing=len(r['missing']),distinguished=len(r['dist']),generic_accounts=len(r['users']-r['dist']),generic_classes=len(r['groups']),quotient_assignments=str(len(r['domain'])**len(r['missing'])),method=old['method']))
  if old['method']=='exact_grouped_direct_role_integer_allocation':
   start=time.time();dr=direct_dp(r);expected={k:old['endpoints'][k]['range'] for k in KEYS};assert dr==expected,(idx,dr,expected)
   direct_rows.append(dict(project=idx,ranges=dr,all_nine_ranges_match=True,seconds=time.time()-start));save('direct_dp_ranges.json',direct_rows);print(f'PASS direct-DP project {idx}: nine ranges match',flush=True)
  if old['method']=='exhaustive_author_equivalence_classes':
   start=time.time();n,ranges=enumerate_ranges(r,[-1]+sorted(r['users']));nq,qranges=enumerate_ranges(r,r['domain'])
   expected={k:old['endpoints'][k]['range'] for k in KEYS};assert ranges==qranges==expected
   six.append(dict(project=idx,full_assignments=n,quotient_assignments=nq,ranges=ranges,all_nine_ranges_match=True,seconds=time.time()-start));save('six_graph_ranges.json',six);print(f'PASS project {idx}: full={n}, quotient={nq}, nine ranges match',flush=True)
 assert len(rows)==100 and len(six)==6 and len(direct_rows)==25 and mc==139
 assert sum(s['full_assignments'] for s in six)==3629164 and sum(s['quotient_assignments'] for s in six)==179551
 save('structure.json',dict(rows=rows,population=dict(pop),missing_comments_with_missing_parents=mc));save('input_hashes.json',inputs)
 save('summary.json',dict(status='PASS',implementation='Reconstructed independent checker, not original checker bytes',graphs=100,full_assignments=3629164,quotient_assignments=179551,metric_intervals=54,direct_dp_graphs=25,direct_dp_metric_intervals=225,source_sha256=digest(Path(__file__)),unrestored_claims=['Exact historical 2736 generic-account-signature test specification/source'],scope='R full/quotient enumeration, direct-allocation DP and structural domain checks, not whole-paper reproduction'))
 print('PASS 100 structural checks; 139 parent links; 3629164 full assignments; 179551 quotient assignments; 54 intervals',flush=True)
if __name__=='__main__':main()

#!/usr/bin/env python3
"""Post-hoc explanatory reconstruction; not original authors' recovered code.
No EBCE scores, display rules, data modifications, or native API lookups.
"""
import json,csv,hashlib,itertools,collections,pathlib,datetime
BASE=pathlib.Path(__file__).resolve().parent
SRC=BASE.parents[1]/'bridge12/general_result/noncoding_roles_public'
ROLES=['developer','reporter','merger','reviewer','commenter','cheerleader']
def rows(p):
 with p.open(newline='',encoding='utf-8-sig') as f:return list(csv.DictReader(f))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,rs):
 with p.open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rs[0]));w.writeheader();w.writerows(rs)

def main():
 infos=rows(SRC/'analysis/repo_information.csv');grp=collections.defaultdict(collections.Counter)
 for r in rows(SRC/'analysis/groups_information.csv'):grp[r['repo']][frozenset(r['group'].split('-'))]+=int(r['groupSize'])
 variants=list(itertools.product([False,True],repeat=4))
 names={v:('include_bot' if v[0] else 'user_only')+'__'+('exclusive_merged_commit' if v[1] else 'literal_commit_overlap')+'__'+('other_all_parents' if v[2] else 'other_issue_only') +'__'+('absence_is_other' if v[3] else 'positive_other_witness') for v in variants}
 allcmp=[];aggs=[];traces=[]
 for info in infos:
  p=SRC/'graphs'/(info['index'].zfill(2)+'__'+info['repo'].replace('/','__')+'__graph.json')
  g=json.loads(p.read_text())[1]['graphJSON'][1];add=g['sortedNodeAddresses'];nodes={n['index']:n for n in g['nodes']};edges=[(j,e) for j,e in enumerate(g['edges']) if e['srcIndex'] in nodes and e['dstIndex'] in nodes]
  def typ(i):return add[i][3] if add[i][2]=='USERLIKE' else add[i][2]
  authors=collections.defaultdict(set);parents=collections.defaultdict(set);merged=collections.defaultdict(set)
  for j,e in edges:
   s,t,k=e['srcIndex'],e['dstIndex'],e['address'][2]
   if k=='AUTHORS':authors[t].add(s)
   elif k=='HAS_PARENT':parents[s].add(t)
   elif k=='MERGED_AS':merged[t].add(s)
  for v in variants:
   include_bot,exclusive,broad,absence=v;user_types={'USER','BOT'} if include_bot else {'USER'}
   users={i for i in nodes if typ(i) in user_types};membership={u:set() for u in users};counts=collections.Counter();actions=[]
   for j,e in edges:
    u,t,k=e['srcIndex'],e['dstIndex'],e['address'][2]
    if u not in users:continue
    roles=set();target=typ(t);causes=[]
    if k=='AUTHORS':
     if target=='COMMIT':
      ismerge=any(typ(pa)=='PULL' for pa in merged[t])
      if not (exclusive and ismerge):roles.add('developer')
      if ismerge:roles.add('merger')
     elif target=='PULL':roles.add('developer')
     elif target=='REVIEW':roles.add('reviewer')
     elif target=='ISSUE':roles.add('reporter')
     elif target=='COMMENT':
      for pa in parents[t]:
       pt=typ(pa)
       if pt=='PULL' and u in authors[pa]:roles.add('developer')
       elif pt=='REVIEW' and u in authors[pa]:roles.add('reviewer')
       elif pt=='ISSUE' and u in authors[pa]:roles.add('reporter')
       if pt in ({'ISSUE','PULL','REVIEW'} if broad else {'ISSUE'}) and ((u not in authors[pa]) if absence else any(typ(z) in user_types and z!=u for z in authors[pa])):roles.add('commenter')
    elif k=='REACTS' and target in {'ISSUE','PULL','REVIEW','COMMENT'}:
     if ((u not in authors[t]) if absence else any(typ(z) in user_types and z!=u for z in authors[t])):roles.add('cheerleader')
    if roles:membership[u]|=roles;counts.update(roles)
    if v==(True,True,True,True) and roles:actions.append({'edge_index':j,'actor_index':u,'actor_type':typ(u),'target_index':t,'target_type':target,'roles':sorted(roles)})
   conf=collections.Counter(frozenset(z) for z in membership.values() if z);released=grp[info['repo']]
   aggs.append({'repo':info['repo'],'variant':names[v],'nonempty_actor_rows':sum(conf.values()),'released_nonempty_actor_rows':int(info['sizeUsers']),'exact_role_groups_match':conf==released,'zero_role_users':sum(not z for z in membership.values()),'group_l1_difference':sum(abs(conf[k]-released[k]) for k in conf.keys()|released.keys())})
   for role in ROLES:
    for q,x,y in [('actors',sum(role in z for z in membership.values()),int(info[role+'s'])),('actions',counts[role],int(info[role+'_actions']))]:allcmp.append({'repo':info['repo'],'variant':names[v],'role':role,'quantity':q,'reconstructed':x,'released':y,'difference':x-y,'match':x==y})
   if v==(True,True,True,True):
    # Retain full per-actor membership and source-located actions only for downstream checking, not anonymity-safe.
    traces.append({'repo':info['repo'],'source_path':str(p.relative_to(BASE.parents[2])),'source_sha256':sha(p),'membership':[{ 'actor_index':u,'actor_address':add[u],'roles':sorted(z)} for u,z in sorted(membership.items()) if z], 'actions':actions})
  print(info['index'],info['repo'],flush=True)
 write(BASE/'variant_comparisons.csv',allcmp);write(BASE/'variant_groups.csv',aggs)
 summary=[]
 for v in variants:
  name=names[v];r=[x for x in allcmp if x['variant']==name];a=[x for x in aggs if x['variant']==name]
  summary.append({'variant':name,'passing':sum(x['match'] for x in r),'comparisons':len(r),'exact_group_repositories':sum(x['exact_role_groups_match'] for x in a),'total_group_l1':sum(x['group_l1_difference'] for x in a),'role_quantity_pass':{role+'_'+q:sum(x['match'] for x in r if x['role']==role and x['quantity']==q) for role in ROLES for q in ['actors','actions']}})
 (BASE/'DIAGNOSIS_RESULTS.json').write_text(json.dumps({'scope':'post-hoc finite explanatory hypotheses; missing original extractor; not a correction of original study','timestamp_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'variants':summary,'source_repo_commit':'987c7e9bc19b46144c4e31ee3c1070b39ce7e454','script_sha256':sha(pathlib.Path(__file__))},indent=2)+'\n')
 (BASE/'reconstructed_trace_controlled.json').write_text(json.dumps(traces,separators=(',',':'))+'\n')
 print(json.dumps(summary,indent=2))
if __name__=='__main__':main()

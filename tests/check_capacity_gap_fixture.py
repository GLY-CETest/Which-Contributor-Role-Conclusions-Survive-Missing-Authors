"""Constructed role-instance sanity check, not an empirical observation."""
from itertools import product,combinations
import json
from pathlib import Path
import argparse
ap=argparse.ArgumentParser();ap.add_argument("--out",type=Path,required=True);args=ap.parse_args()
assert not args.out.exists(),"Use a new output file"
assert Path(__file__).resolve().parents[1] not in args.out.resolve().parents,"Output must be outside package"
# Four accounts require the three missing Comment targets in each triple.
triples=((0,2,4),(0,3,5),(1,2,5),(1,3,4))
# 0..3 accounts, 4 known Issue owner (permanent DEV-REP), 5 external.
assert all(set(a)&set(b) for a,b in combinations(triples,2))
maximum=-1; witness=None; worlds=0; histogram={}
for assignment in product(range(6),repeat=6):
 roles=[]
 for u,t in enumerate(triples):
  q=set()
  if any(v==u for v in assignment):q.add('COM')
  if any(assignment[o]!=u for o in t):q.add('CHE')
  roles.append(q)
 roles.append({'DEV','REP'})
 score=sum(q=={'COM'} for q in roles)-sum(q=={'REP'} for q in roles)
 histogram[str(score)]=histogram.get(str(score),0)+1
 if score>maximum:maximum=score;witness=assignment
 worlds+=1
assert worlds==6**6 and maximum==1
out={'kind':'constructed_not_empirical','models':['R','T','P'],'known_issue_owner':'w','known_owner_roles':['DEV','REP'],'comments_all_on_known_issue':True,'reaction_bundles':triples,'counted_accounts':5,'missing_comments':6,'typed_supply_upper':4,'bundle_size_capacity_upper':2,'exact_maximum':maximum,'worlds_enumerated':worlds,'attaining_assignment':witness,'objective_histogram':histogram,'reason':'Every pair of candidate bundles shares a Comment; one author per Comment prevents choosing two.'}
args.out.write_text(json.dumps(out,indent=2)+'\n')
print(json.dumps(out,indent=2))

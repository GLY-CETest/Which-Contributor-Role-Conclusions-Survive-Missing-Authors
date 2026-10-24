#!/usr/bin/env python3
"""Small exhaustive oracle independent of compute.sat2's SCC algorithm."""
import itertools
import json
import pathlib
import random
from compute import sat2

seed = 1234
rng = random.Random(seed)
trials = 10_000
for trial in range(trials):
    n = rng.randrange(1,7)
    literals = list(range(1,n+1)) + list(range(-n,0))
    clauses = [tuple(rng.choices(literals,k=rng.randrange(0,3)))
               for _ in range(rng.randrange(0,14))]
    expected = any(all(any(values[abs(lit)-1] if lit > 0
                          else not values[abs(lit)-1] for lit in clause)
                       for clause in clauses)
                   for values in itertools.product((False,True),repeat=n))
    assert sat2(clauses) == expected, (trial,clauses)
result = {'test':'2-SAT versus exhaustive truth tables','seed':seed,
          'trials':trials,'max_variables':6,'failures':0}
path = pathlib.Path(__file__).resolve().parent/'solver_validation.json'
path.write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result))

from pathlib import Path
import numpy as np,json,sys
from policy import adaptive, adaptive_observed
ROOT=Path(__file__).resolve().parent
rng=np.random.default_rng(1302026)
checks=0; legacy_diff=0
for _ in range(500):
 n=40; mask=np.sort(rng.choice(n,20,False)); l=rng.uniform(-100,30,n); u=l+rng.uniform(0,100,n); mu=rng.uniform(l,u); a=rng.uniform(l,u)
 obs=np.ones(n,bool);obs[mask]=False
 order=adaptive(a,l,u,mask,mu)
 # Alter all not-yet-revealed outcomes, preserving the observed history.
 for k in range(len(mask)):
  b=a.copy(); hidden=mask[order[k:]];b[hidden]=rng.uniform(l[hidden],u[hidden]);
  assert np.array_equal(adaptive(b,l,u,mask,mu)[:k+1],order[:k+1]);checks+=1
 seen=[]
 def reveal(i):
  assert i in mask and i not in seen;seen.append(i);return a[i]
 assert np.array_equal(adaptive_observed(l,u,mask,mu,a[obs].sum(),reveal),order)
 assert len(seen)==len(mask)
print(json.dumps({'synthetic_cases':500,'counterfactual_prefix_checks':checks,'callback_protocol_checks':500,'failures':0},indent=2))

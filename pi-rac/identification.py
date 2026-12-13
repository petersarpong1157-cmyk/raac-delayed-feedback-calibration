"""Core functions extracted from Stage 12D2 joint_source.py.
Specialized to 90% interval scores and support [0,100].
This module does not include the empirical inputs or replay driver.
"""
import numpy as np

def score(l,u,y): return u-l+20*max(l-y,0)+20*max(y-u,0)
def options(l,u,L,U):
    knots=sorted(set([0.,100.,l,u,L,U])); assert min(knots)>=0 and max(knots)<=100
    d=lambda y:score(l,u,y)-score(L,U,y)
    a=[]
    for v in knots: a.append((int(l<=v<=u),int(L<=v<=U),d(v),d(v)))
    for v,w in zip(knots,knots[1:]):
        m=(v+w)/2; a.append((int(l<=m<=u),int(L<=m<=U),min(d(v),d(w)),max(d(v),d(w))))
    return a
def extremum(opts,k,upper):
    # each row can choose coverage 0 or 1. Choose unconstrained optimum, then cheapest switches to reach k.
    forced=0; total=0.; gains=[]; sign=-1 if upper else 1
    for a in opts:
        v={c:min(sign*t[3 if upper else 2] for t in a if t[0]==c) for c in {t[0] for t in a}}
        if 0 not in v: forced+=1; total+=v[1]
        elif 1 not in v: total+=v[0]
        elif v[1]<=v[0]: forced+=1; total+=v[1]
        else: total+=v[0]; gains.append(v[1]-v[0])
    need=max(0,k-forced)
    if need>len(gains): return np.nan
    return sign*(total+sum(sorted(gains)[:need]))

import numpy as np,pandas as pd,itertools,json,hashlib
from scipy.optimize import linprog
from scipy.sparse import coo_matrix
from pathlib import Path
ROOT=Path(__file__).resolve().parent

def diff(t,y):
 l,u,L,U=t
 return u-l-U+L+20*(max(l-y,0)+max(y-u,0)-max(L-y,0)-max(y-U,0))
def knots(t):return sorted({0.,100.,*(v for v in t if 0<=v<=100)})
def bound(rows,lo,hi,sign):
 n=len(rows);k=[knots(t) for t in rows];idx=np.repeat(np.arange(n),[len(v) for v in k]);ys=np.concatenate(k);cs=np.array([diff(rows[i],y) for i,y in zip(idx,ys)])
 eq=coo_matrix((np.ones(len(idx)),(idx,np.arange(len(idx)))),shape=(n,len(idx))).tocsc()
 res=linprog(sign*cs,A_eq=eq,b_eq=np.ones(n),A_ub=np.vstack([ys,-ys]),b_ub=[n*hi,-n*lo],bounds=(0,None),method='highs-ds');assert res.success,res.message
 witness=np.bincount(idx,weights=res.x*ys,minlength=n);assert lo-1e-7<=witness.mean()<=hi+1e-7
 actual=sum(diff(t,y) for t,y in zip(rows,witness));outer=sign*res.fun
 assert sign*(actual-outer)>=-1e-6
 fractional=int(sum(np.bincount(idx,weights=(res.x>1e-8).astype(int),minlength=n)>1));return outer,actual,fractional

def brute(rows,m):
 # With one sum equality, each cell polytope vertex has all but at most one coordinate at a knot.
 vals=[];n=len(rows)
 for j in range(n):
  others=[i for i in range(n) if i!=j]
  for v in itertools.product(*(knots(rows[i]) for i in others)):
   y=m*n-sum(v)
   if 0<=y<=100:vals.append(diff(rows[j],y)+sum(diff(rows[i],a) for i,a in zip(others,v)))
 return min(vals),max(vals)
def main():
 rng=np.random.default_rng(1304);checks=0;maxgap=0;maxfrac=0
 for _ in range(100):
  rows=[tuple(np.r_[np.sort(rng.integers(0,101,2)),np.sort(rng.integers(0,101,2))]) for j in range(3)];m=float(rng.integers(0,101));l,u=brute(rows,m)
  for s,w in [(1,l),(-1,u)]:
   o,a,f=bound(rows,m,m,s);assert s*(w-o)>=-1e-6 and s*(a-w)>=-1e-6;checks+=1;maxgap=max(maxgap,abs(a-o));maxfrac=max(maxfrac,f)
 src=ROOT.parent/'PI_RAC_Stage10H/intervals.csv';x=pd.read_csv(src);x=x[(x.status!='structural_gap')&(x.model=='Gradient Boosting')];out=[]
 for comp in ['Safe fixed','Safe adaptive']:
  z=x[x.method=='Safe PI-RAC'].merge(x[x.method==comp],on=['group_id','period'],suffixes=('_a','_b'),validate='one_to_one');p=z.status_a.eq('published');assert len(z)==4900 and (~p).sum()==1472 and (z.status_a==z.status_b).all();n=len(z);d=(z.loc[p,'score_a']-z.loc[p,'score_b']).sum();mean=z.loc[p,'revenue_decrease_pct_a'].mean();rows=list(z.loc[~p,['lower_a','upper_a','lower_b','upper_b']].itertuples(index=False,name=None))
  for lo,hi in [(0,100),(10,20),(20,30),(30,40),(40,50),(50,60),(60,70),(70,80),(80,90),(mean,mean),(max(0,mean-5),min(100,mean+5))]:
   l,li,lf=bound(rows,lo,hi,1);u,ui,uf=bound(rows,lo,hi,-1);out.append(dict(comparator=comp,mean_lower=lo,mean_upper=hi,outer_lower=(d+l)/n,witness_lower=(d+li)/n,witness_upper=(d+ui)/n,outer_upper=(d+u)/n,max_gap=max(li-l,u-ui)/n,fractional_rows=max(lf,uf),published_mean=mean))
 pd.DataFrame(out).to_csv(ROOT/'aggregate_sensitivity.csv',index=False);audit=dict(seed=1304,small_exact_bracket_checks=checks,max_small_gap=maxgap,max_small_fractional_rows=maxfrac,empirical_configurations=len(out),input_sha256=hashlib.sha256(src.read_bytes()).hexdigest());(ROOT/'audit.json').write_text(json.dumps(audit,indent=2));print(audit);print(pd.DataFrame(out).to_string(index=False))
if __name__=='__main__':main()

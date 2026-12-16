import itertools, numpy as np, pandas as pd, json, hashlib
from pathlib import Path
from scipy.optimize import milp, LinearConstraint, Bounds
from scipy.sparse import coo_matrix
from fractions import Fraction
ROOT=Path(__file__).resolve().parent

def states(a,b,l,u,L,U,alpha=.1):
    assert a<=b and l<=u and L<=U and 0<alpha<1
    knots=sorted({a,b,*[v for v in (l,u,L,U) if a<=v<=b]})
    def d(y): return (u-l)-(U-L)+2/alpha*(max(l-y,0)+max(y-u,0)-max(L-y,0)-max(y-U,0))
    def key(y): return int(l<=y<=u),int(L<=y<=U)
    out={}
    def add(k,x,y):
        lo,hi=out.get(k,(np.inf,-np.inf));out[k]=(min(lo,x,y),max(hi,x,y))
    for v in knots:add(key(v),d(v),d(v))
    for v,w in zip(knots,knots[1:]):add(key((v+w)/2),d(v),d(w))
    return out

def dp(rows,ka,kb,upper=False):
    # Saturate counts at lower thresholds; each row contributes one state.
    sign=-1 if upper else 1
    tab={(0,0):0.}
    for row in rows:
        nxt={}
        for (a,b),v in tab.items():
            for (x,y),ends in row.items():
                k=(min(ka,a+x),min(kb,b+y)); c=v+sign*ends[int(upper)]
                nxt[k]=min(nxt.get(k,np.inf),c)
        tab=nxt
    return sign*tab.get((ka,kb),np.inf)

def solve(rows,ka,kb,upper=False):
    sign=-1 if upper else 1; n=len(rows); ii=[];jj=[];vv=[];cost=[]
    for i,row in enumerate(rows):
        for (a,b),ends in row.items():
            j=len(cost);cost.append(sign*ends[int(upper)]);ii.extend([i,n,n+1]);jj.extend([j]*3);vv.extend([1,a,b])
    m=coo_matrix((vv,(ii,jj)),shape=(n+2,len(cost))).tocsc(); lo=np.r_[np.ones(n),ka,kb]; hi=np.r_[np.ones(n),np.inf,np.inf]
    res=milp(cost,integrality=np.ones(len(cost)),bounds=Bounds(0,1),constraints=LinearConstraint(m,lo,hi),options={'mip_rel_gap':0.,'time_limit':15})
    return (sign*res.fun if res.success else None),int(res.status),getattr(res,'mip_gap',None)

def main():
    rng=np.random.default_rng(1303); checks=0; solver_checks=0
    for _ in range(100):
        rows=[states(0,10,*sorted(rng.integers(-2,13,2)),*sorted(rng.integers(-2,13,2))) for j in range(5)]
        combos=list(itertools.product(*[list(r.items()) for r in rows]))
        for ka,kb in itertools.product(range(6),repeat=2):
            feas=[t for t in combos if sum(s[0][0] for s in t)>=ka and sum(s[0][1] for s in t)>=kb]
            for upper in [False,True]:
                want=(max if upper else min)(sum(s[1][int(upper)] for s in t) for t in feas) if feas else (-np.inf if upper else np.inf)
                assert np.isclose(dp(rows,ka,kb,upper),want);checks+=1
        ka,kb=map(int,rng.integers(0,6,2))
        for upper in [False,True]:
            v,status,gap=solve(rows,ka,kb,upper);want=dp(rows,ka,kb,upper)
            assert (status==2 and not np.isfinite(want)) or (status==0 and np.isclose(v,want));solver_checks+=1
    src=ROOT.parent/'PI_RAC_Stage10H/intervals.csv'; x=pd.read_csv(src);x=x[(x.status!='structural_gap')&(x.model=='Gradient Boosting')]; results=[]
    for comparator in ['Safe fixed','Safe adaptive']:
        z=x[x.method=='Safe PI-RAC'].merge(x[x.method==comparator],on=['group_id','period'],suffixes=('_a','_b'),validate='one_to_one'); assert len(z)==4900 and (z.status_a==z.status_b).all()
        p=z.status_a.eq('published');pub=z[p];y=pub.revenue_decrease_pct_a;assert np.allclose(y,pub.revenue_decrease_pct_b)
        ca=int(((pub.lower_a<=y)&(y<=pub.upper_a)).sum());cb=int(((pub.lower_b<=y)&(y<=pub.upper_b)).sum());d=(pub.score_a-pub.score_b).sum();n=len(z)
        rows=[states(0,100,*t) for t in z.loc[~p,['lower_a','upper_a','lower_b','upper_b']].itertuples(index=False,name=None)]
        for ta,tb in [('0','0'),('0.95','0.95'),('0.98','0'),('0.98','0.95'),('0.98','0.98')]:
            def quota(t,c): q=Fraction(t)*n;return max(0,(q.numerator+q.denominator-1)//q.denominator-c)
            ka,kb=quota(ta,ca),quota(tb,cb); l,ls,lg=solve(rows,ka,kb);u,us,ug=solve(rows,ka,kb,True)
            results.append(dict(comparator=comparator,target_a=ta,target_b=tb,required_a=ka,required_b=kb,lower=None if l is None else (d+l)/n,upper=None if u is None else (d+u)/n,lower_status=ls,upper_status=us,lower_gap=lg,upper_gap=ug))
    pd.DataFrame(results).to_csv(ROOT/'empirical_joint_bounds.csv',index=False)
    audit=dict(seed=1303,dp_exhaustive_checks=checks,milp_dp_checks=solver_checks,input_sha256=hashlib.sha256(src.read_bytes()).hexdigest(),empirical_rows=len(results),scope='retrospective exploratory; both constraints hypothetical; state extrema may be limits; floating-point MILP solver tolerances')
    (ROOT/'audit.json').write_text(json.dumps(audit,indent=2));print(audit); print(pd.DataFrame(results).to_string(index=False))
if __name__=='__main__':main()

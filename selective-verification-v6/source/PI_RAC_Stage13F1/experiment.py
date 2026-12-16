from pathlib import Path
import itertools, json, hashlib
import numpy as np,pandas as pd
from statsmodels.datasets import star98
from sklearn.linear_model import Ridge
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.ensemble import GradientBoostingRegressor
ROOT=Path(__file__).resolve().parent
SEED=130612026
rng=np.random.default_rng(SEED)
TOL=1e-7

def score(t,y):
 a,b,c,d=t.T
 return b-a-d+c+20*(np.maximum(a-y,0)+np.maximum(y-b,0)-np.maximum(c-y,0)-np.maximum(y-d,0))
def extrema(t):
 v=np.column_stack([score(t,x) for x in [0,100,*t.T]])
 return v.min(1),v.max(1)
def knapsack(w,c,B):
 v=np.zeros(B+1)
 for wi,ci in zip(w,c):
  if ci<=B:v[ci:]=np.maximum(v[ci:],v[:-ci]+wi)
 return v[B]
def greedy(w,c,B,o):
 total=0
 for i in o:
  if c[i]<=B:B-=c[i];total+=w[i]
 return total
from policy import adaptive
def main():
 con=[];cost=[];rows=[];metrics=[];checks=0;optchecks=0
 for _ in range(250):
  w=rng.uniform(0,50,9);c=rng.integers(1,8,9);B=int(rng.integers(0,c.sum()+1));best=max(sum(w[list(s)]) for k in range(10) for s in itertools.combinations(range(9),k) if sum(c[list(s)])<=B);assert abs(knapsack(w,c,B)-best)<TOL
 # STAR98: district-level percent above national mathematics median. Cross-sectional prediction, not temporal forecast.
 d=star98.load_pandas().data.copy();y=100*d.NABOVE.to_numpy()/(d.NABOVE+d.NBELOW).to_numpy();X=d.iloc[:,2:14].to_numpy();p=rng.permutation(len(y));fit=p[:121];cal=p[121:181];te=p[181:];assert len(y)==303 and np.isfinite(X).all() and np.all((y>=0)&(y<=100));d['outcome_pct']=y;d['split']='test';d.loc[fit,'split']='fit';d.loc[cal,'split']='cal';d.to_csv(ROOT/'star98_source.csv',index_label='row_id')
 models={'constant':np.full(len(y),y[fit].mean()),'ridge':make_pipeline(StandardScaler(),Ridge(alpha=10)).fit(X[fit],y[fit]).predict(X),'GB':GradientBoostingRegressor(n_estimators=100,max_depth=2,learning_rate=.05,random_state=SEED).fit(X[fit],y[fit]).predict(X)}
 ints={};f=pd.DataFrame({'row_id':te,'outcome_pct':y[te]});datasets=[]
 for name,p in models.items():
  q=np.sort(abs(y[cal]-p[cal]))[int(np.ceil((len(cal)+1)*.9))-1];v=np.column_stack([np.clip(p-q,0,100),np.clip(p+q,0,100)]);ints[name]=v;f[name+'_lower']=v[te,0];f[name+'_upper']=v[te,1];l,u=v[te].T;metrics.append(dict(model=name,coverage=np.mean((y[te]>=l)&(y[te]<=u)),mean_score=np.mean(u-l+20*(np.maximum(l-y[te],0)+np.maximum(y[te]-u,0))),mean_width=np.mean(u-l)))
 f.to_csv(ROOT/'star98_heldout.csv',index=False);pd.DataFrame(metrics).to_csv(ROOT/'star98_metrics.csv',index=False)
 for a,b in itertools.combinations(ints,2):
  t=np.column_stack([ints[a][te],ints[b][te]]);ct=np.column_stack([ints[a][cal],ints[b][cal]]);datasets.append(('STAR98',a+' vs '+b,t,y[te],y[cal],score(ct,y[cal]).mean()))
 old=pd.read_csv(ROOT.parent/'PI_RAC_Stage13F/heldout_forecasts.csv');s=pd.read_csv(ROOT.parent/'PI_RAC_Stage13F/source_unemployment.csv');pinfo=pd.read_csv(ROOT.parent/'PI_RAC_Stage13F/pair_metrics.csv');
 for a,b in itertools.combinations(['persistence','AR4','GB'],2):
  t=old[[a+'_lower',a+'_upper',b+'_lower',b+'_upper']].to_numpy();p=a+' vs '+b;datasets.append(('unemployment',p,t,old.unemp.to_numpy(),s.unemp.iloc[80:120].to_numpy(),pinfo.loc[pinfo.pair==p,'calibration_difference'].iloc[0]))
 bt=pd.read_csv(ROOT.parent/'PI_RAC_Stage10H/intervals.csv');bt=bt[(bt.model=='Gradient Boosting')&(bt.status!='structural_gap')];unknown=[]
 for b in ['Safe fixed','Safe adaptive']:
  z=bt[bt.method=='Safe PI-RAC'].merge(bt[bt.method==b],on=['group_id','period'],suffixes=('_a','_b'),validate='one_to_one');z=z[z.status_a!='published'];assert len(z)==1472;unknown.append(('BTOS suppressed',b,z[['lower_a','upper_a','lower_b','upper_b']].to_numpy()))
 for dom,pair,t in unknown+[(d,p,t) for d,p,t,*_ in datasets]:
  l,u=extrema(t);w=u-l;n=len(w);s=np.sort(w)[::-1];g=np.r_[0,np.cumsum(s)]/w.sum();con.append(dict(domain=dom,pair=pair,n=n,zero_share=np.mean(w<=TOL),top10_share=g[int(np.ceil(n*.1))],top25_share=g[int(np.ceil(n*.25))],k50=np.searchsorted(g,.5),k90=np.searchsorted(g,.9),effective_n=w.sum()**2/(w@w),gini=((2*np.arange(1,n+1)-n-1)@s[::-1])/(n*w.sum())))
  for scenario in ['uniform','independent','score_correlated']:
   c=np.ones(n,int) if scenario=='uniform' else (rng.integers(1,11,n) if scenario=='independent' else 1+np.floor(9*w/max(w)).astype(int));
   for frac in [.05,.1,.25,.5]:
    B=max(1,int(c.sum()*frac));best=knapsack(w,c,B);ratio=greedy(w,c,B,np.argsort(-w/c,kind='stable'));rank=greedy(w,c,B,np.argsort(-w,kind='stable'));random=np.mean([greedy(w,c,B,rng.permutation(n)) for _ in range(50)]);assert max(ratio,rank,random)<=best+TOL;cost.append(dict(domain=dom,pair=pair,cost_scenario=scenario,budget_fraction=frac,budget=B,total_cost=c.sum(),optimal=best/w.sum(),ratio=ratio/w.sum(),range=rank/w.sum(),random=random/w.sum()))
 for dom,pair,t,yt,draws,caldiff in datasets:
  l,u=extrema(t);w=u-l;actual=score(t,yt);truth=actual.sum();N=len(yt);mu=np.column_stack([score(t,z) for z in draws]).mean(1);assert np.all(mu>=l-TOL) and np.all(mu<=u+TOL)
  for frac in [.3,.6]:
   M=round(N*frac)
   for mech in ['MCAR','MNAR_high','MNAR_low']:
    for rep in range(100):
     zz=(yt-yt.mean())/yt.std();pr=None if mech=='MCAR' else np.exp(np.clip((1 if mech=='MNAR_high' else -1)*1.5*zz,-10,10));pr=None if pr is None else pr/pr.sum();mask=np.sort(rng.choice(N,M,False,p=pr));wd=w[mask];direction=u-mu if caldiff<=0 else mu-l
     orders={'range':np.argsort(-wd,kind='stable'),'random':rng.permutation(M),'endpoint':np.argsort(-np.abs(t[mask,:2]-t[mask,2:]).sum(1),kind='stable'),'fixed_direction':np.argsort(-direction[mask],kind='stable'),'adaptive_direction':adaptive(actual,l,u,mask,mu)};best=np.r_[0,np.cumsum(np.sort(wd)[::-1])];known=actual[np.setdiff1d(np.arange(N),mask)].sum()
     for pol,o in orders.items():
      take=mask[o];L=np.r_[known+l[mask].sum(),known+l[mask].sum()+np.cumsum(actual[take]-l[take])];H=np.r_[known+u[mask].sum(),known+u[mask].sum()-np.cumsum(u[take]-actual[take])];assert np.all(L<=truth+TOL) and np.all(H>=truth-TOL);checks+=M+1;cert=(H<-TOL)|(L>TOL);assert not np.any((H<-TOL)&(truth>=0)) and not np.any((L>TOL)&(truth<=0));first=int(np.flatnonzero(cert)[0]) if cert.any() else M+1;red=np.r_[0,np.cumsum(wd[o])];assert np.all(red<=best+TOL);optchecks+=M+1
      for f in [0,.1,.25,.5,.75,1.]:
       k=round(M*f);rows.append(dict(domain=dom,pair=pair,missing_fraction=frac,mechanism=mech,rep=rep,policy=pol,budget_fraction=f,k=k,width_removed=red[k]/wd.sum(),certified=int(cert[k]),first_certificate=first,first_fraction=first/M,true_difference=truth/N))
 pd.DataFrame(con).to_csv(ROOT/'concentration.csv',index=False);pd.DataFrame(cost).to_csv(ROOT/'cost_results.csv',index=False);r=pd.DataFrame(rows);r.to_csv(ROOT/'decision_trials.csv.gz',index=False,compression={'method':'gzip','mtime':0});summary=r.groupby(['domain','missing_fraction','policy','budget_fraction']).agg(width_removed=('width_removed','mean'),certification_rate=('certified','mean'),first_certificate_fraction=('first_fraction','mean')).reset_index();summary.to_csv(ROOT/'decision_summary.csv',index=False);r.groupby(['domain','pair','missing_fraction','mechanism','policy','budget_fraction']).agg(width_removed=('width_removed','mean'),certification_rate=('certified','mean'),first_certificate_fraction=('first_fraction','mean')).reset_index().to_csv(ROOT/'decision_detailed_summary.csv',index=False)
 audit=dict(seed=SEED,knapsack_exhaustive_checks=250,prefix_containment_checks=checks,width_optimality_checks=optchecks,false_sign_certificates=0,trial_rows=len(r),cost_cases=len(cost),concentration_cases=len(con),star98_n=303,star98_fit=121,star98_cal=60,star98_test=122,replications_per_pair_fraction_mechanism=100,prior_inputs={p:hashlib.sha256((ROOT.parent/p).read_bytes()).hexdigest() for p in ['PI_RAC_Stage10H/intervals.csv','PI_RAC_Stage13F/heldout_forecasts.csv','PI_RAC_Stage13F/source_unemployment.csv','PI_RAC_Stage13F/pair_metrics.csv']});(ROOT/'audit.json').write_text(json.dumps(audit,indent=2));print(json.dumps(audit,indent=2));print(pd.DataFrame(con).to_string(index=False));print(summary[summary.budget_fraction.eq(.5)].to_string(index=False));print(pd.DataFrame(metrics).to_string(index=False))
if __name__=='__main__':main()

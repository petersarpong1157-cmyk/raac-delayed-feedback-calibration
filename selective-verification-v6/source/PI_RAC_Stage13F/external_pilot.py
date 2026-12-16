from pathlib import Path
import json, hashlib, itertools
import numpy as np, pandas as pd, statsmodels, sklearn
from statsmodels.datasets import macrodata
from sklearn.linear_model import LinearRegression
from sklearn.ensemble import GradientBoostingRegressor
ROOT=Path(__file__).resolve().parent
SEED=13062026

def score(t,y):
 a,b,c,d=np.moveaxis(t,-1,0)
 return b-a-d+c+20*(np.maximum(a-y,0)+np.maximum(y-b,0)-np.maximum(c-y,0)-np.maximum(y-d,0))
def extremes(t):
 knots=np.column_stack((np.zeros(len(t)),np.full(len(t),100.),t))
 v=np.column_stack([score(t,knots[:,j]) for j in range(knots.shape[1])]);return v.min(1),v.max(1)
def main():
 rng=np.random.default_rng(SEED)
 data=macrodata.load_pandas().data[['year','quarter','unemp']].copy();data.to_csv(ROOT/'source_unemployment.csv',index=False)
 y=data.unemp.to_numpy();assert len(y)==203 and np.isfinite(y).all() and ((y>=0)&(y<=100)).all()
 # Fit using first 80 quarters; calibrate using next 40; final 83 quarters are held out.
 idx=np.arange(4,len(y));X=np.stack([y[idx-j] for j in range(1,5)],axis=1);tr=idx<80;cal=(idx>=80)&(idx<120);te=idx>=120
 pred={'persistence':X[:,0], 'AR4':LinearRegression().fit(X[tr],y[idx[tr]]).predict(X),'GB':GradientBoostingRegressor(n_estimators=100,max_depth=2,learning_rate=.05,random_state=SEED).fit(X[tr],y[idx[tr]]).predict(X)}
 intervals={}; metrics=[]; f=data.iloc[idx[te]].copy();N=te.sum();yt=y[idx[te]]
 for name,p in pred.items():
  res=np.abs(y[idx[cal]]-p[cal]);q=np.sort(res)[int(np.ceil((len(res)+1)*.9))-1];t=np.column_stack((np.clip(p[te]-q,0,100),np.clip(p[te]+q,0,100)));intervals[name]=t;f[name+'_lower']=t[:,0];f[name+'_upper']=t[:,1];s=t[:,1]-t[:,0]+20*(np.maximum(t[:,0]-yt,0)+np.maximum(yt-t[:,1],0));metrics.append(dict(model=name,cal_radius=q,coverage=np.mean((yt>=t[:,0])&(yt<=t[:,1])),mean_score=s.mean(),mean_width=np.diff(t).mean()))
 f.to_csv(ROOT/'heldout_forecasts.csv',index=False);pd.DataFrame(metrics).to_csv(ROOT/'forecast_metrics.csv',index=False)
 rows=[];checks=0; comparisons=[]
 for A,B in itertools.combinations(intervals,2):
  t=np.column_stack((intervals[A],intervals[B]));l,u=extremes(t);w=u-l;actual=score(t,yt);truth=actual.mean();assert np.all(actual>=l-1e-9) and np.all(actual<=u+1e-9)
  # Alternative acquisition scores use interval geometry or the calibration-period outcome distribution only.
  draws=y[idx[cal]];d=np.column_stack([score(t,z) for z in draws]);mean=d.mean(1);sd=d.std(1);endpoint=np.abs(t[:,:2]-t[:,2:]).sum(1)
  # Direction chosen from calibration-period forecast performance, not test truth.
  qA=next(m['cal_radius'] for m in metrics if m['model']==A);qB=next(m['cal_radius'] for m in metrics if m['model']==B)
  ca=np.column_stack((np.clip(pred[A][cal]-qA,0,100),np.clip(pred[A][cal]+qA,0,100),np.clip(pred[B][cal]-qB,0,100),np.clip(pred[B][cal]+qB,0,100)))
  caldiff=score(ca,y[idx[cal]]).mean();directional=u-mean if caldiff<=0 else mean-l
  comparisons.append(dict(pair=A+' vs '+B,actual_difference=truth,calibration_difference=caldiff,score_sensitive=int((w>1e-9).sum()),test_n=N))
  for frac in [.3,.6]:
   M=round(N*frac)
   for mech in ['MCAR','MNAR_high','MNAR_low','block']:
    for rep in range(200):
     if mech=='block':mask=np.arange(M)+rng.integers(N-M+1)
     else:
      z=(yt-yt.mean())/yt.std();p=None if mech=='MCAR' else np.exp(np.clip((1 if mech=='MNAR_high' else -1)*1.5*z,-10,10));p=None if p is None else p/p.sum();mask=rng.choice(N,M,replace=False,p=p)
     mask=np.sort(mask);known=actual[np.setdiff1d(np.arange(N),mask)].sum();L0=known+l[mask].sum();U0=known+u[mask].sum();W0=U0-L0
     order={'range':np.argsort(-w[mask],kind='stable'),'random':rng.permutation(M),'endpoint_L1':np.argsort(-endpoint[mask],kind='stable'),'calibration_SD':np.argsort(-sd[mask],kind='stable'),'calibration_directional':np.argsort(-directional[mask],kind='stable')}
     for policy,o in order.items():
      take=mask[o];low=np.r_[L0,L0+np.cumsum(actual[take]-l[take])]/N;high=np.r_[U0,U0-np.cumsum(u[take]-actual[take])]/N
      assert np.all(low<=truth+1e-9) and np.all(high>=truth-1e-9);checks+=len(low)
      certified=(high< -1e-9)|(low>1e-9);assert not np.any((high< -1e-9)&(truth>=0)) and not np.any((low>1e-9)&(truth<=0));first=int(np.flatnonzero(certified)[0]) if certified.any() else M+1
      for b in [0,.1,.25,.5,1]:
       k=round(M*b);rows.append(dict(pair=A+' vs '+B,missing_fraction=frac,mechanism=mech,rep=rep,policy=policy,budget_fraction=b,budget=k,lower=low[k],upper=high[k],width_removed=(1-(high[k]-low[k])*N/W0) if W0>1e-9 else np.nan,certified=int(certified[k]),first_certificate=first))
 pd.DataFrame(comparisons).to_csv(ROOT/'pair_metrics.csv',index=False);r=pd.DataFrame(rows);r.to_csv(ROOT/'trials.csv.gz',index=False,compression={'method':'gzip','mtime':0});s=r.groupby(['pair','missing_fraction','mechanism','policy','budget_fraction','budget']).agg(certification_rate=('certified','mean'),mean_width_removed=('width_removed','mean'),mean_first_certificate=('first_certificate','mean')).reset_index();s.to_csv(ROOT/'summary.csv',index=False)
 # exact range ranking optimality against every baseline for each matched trial, all budgets
 pivot=r.pivot(index=['pair','missing_fraction','mechanism','rep','budget_fraction'],columns='policy',values='width_removed');assert (pivot.drop(columns='range').sub(pivot['range'],axis=0)<=1e-8).all(axis=None)
 audit=dict(seed=SEED,source_n=len(y),fit_n=int(tr.sum()),calibration_n=int(cal.sum()),test_n=int(N),test_start='1989Q1',test_end='2009Q3',pair_count=len(comparisons),replications_per_pair_mechanism_fraction=200,trial_rows=len(r),prefix_containment_checks=checks,false_sign_certificates=0,range_width_optimality_matched_checks=int(pivot.drop(columns='range').size),numpy=np.__version__,pandas=pd.__version__,sklearn=sklearn.__version__,statsmodels=statsmodels.__version__)
 (ROOT/'audit.json').write_text(json.dumps(audit,indent=2)); print(json.dumps(audit,indent=2));print(pd.DataFrame(metrics));print(pd.DataFrame(comparisons));print(s[(s.missing_fraction==.3)&(s.budget_fraction==.25)].groupby('policy')[['certification_rate','mean_width_removed']].mean())
if __name__=='__main__':main()

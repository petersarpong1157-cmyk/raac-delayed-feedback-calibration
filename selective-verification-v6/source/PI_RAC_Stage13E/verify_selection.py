import numpy as np,pandas as pd,itertools,json,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parent
SRC=ROOT.parent/'PI_RAC_Stage10H/intervals.csv'
SEED=1305

def score(t,y):
 l,u,L,U=np.moveaxis(np.asarray(t),-1,0)
 return u-l-U+L+20*(np.maximum(l-y,0)+np.maximum(y-u,0)-np.maximum(L-y,0)-np.maximum(y-U,0))
def extremes(t):
 k=np.column_stack((np.zeros(len(t)),np.full(len(t),100),np.clip(t,0,100)))
 v=np.column_stack([score(t,k[:,i]) for i in range(k.shape[1])]);return v.min(1),v.max(1)
def main():
 rng=np.random.default_rng(SEED);checks=0
 for _ in range(200):
  t=rng.uniform(0,100,(8,4));t[:,:2].sort(axis=1);t[:,2:].sort(axis=1);l,u=extremes(t);w=u-l
  for k in range(9):
   g=np.argsort(-w)[:k];best=max(sum(w[list(s)]) for s in itertools.combinations(range(8),k));assert abs(sum(w[g])-best)<1e-8;checks+=1
 x=pd.read_csv(SRC);x=x[(x.model=='Gradient Boosting')&(x.status!='structural_gap')];out=[];cert=[];sim=[]
 for comp in ['Safe fixed','Safe adaptive']:
  z=x[x.method=='Safe PI-RAC'].merge(x[x.method==comp],on=['group_id','period'],suffixes=('_a','_b'),validate='one_to_one');p=z.status_a.eq('published');assert len(z)==4900 and (~p).sum()==1472 and (z.status_a==z.status_b).all();n=len(z);d=(z.loc[p,'score_a']-z.loc[p,'score_b']).sum();t=z.loc[~p,['lower_a','upper_a','lower_b','upper_b']].to_numpy();l,u=extremes(t);w=u-l;order=np.argsort(-w,kind='stable');total=w.sum();U=len(w);lo=(d+l.sum())/n;hi=(d+u.sum())/n
  for k in [0,10,25,50,100,150,200,235,236,250,500,1000,1472]:
   g=order[:k];red=w[g].sum()/total;rs=np.array([w[rng.choice(U,k,replace=False)].sum()/total for _ in range(1000)]);out.append(dict(comparator=comp,budget=k,targeted_reduction=red,random_expected=k/U,random_mean=rs.mean(),random_p025=np.quantile(rs,.025),random_p975=np.quantile(rs,.975),remaining_width=(total-w[g].sum())/n))
   cert.append(dict(comparator=comp,budget=k,initial_lower=lo,initial_upper=hi,best_possible_upper=hi-w[g].sum()/n,worst_possible_upper=hi,best_possible_lower=lo+w[g].sum()/n,worst_possible_lower=lo))
  # Known published labels: mask 30% uniformly, no retraining, compare verification policies on the same mask.
  t=z.loc[p,['lower_a','upper_a','lower_b','upper_b']].to_numpy();y=z.loc[p,'revenue_decrease_pct_a'].to_numpy();l,u=extremes(t);actual=score(t,y);assert np.all(actual>=l-1e-8) and np.all(actual<=u+1e-8);N=len(y);k_mask=round(.3*N);true=actual.mean()
  for rep in range(200):
   mask=rng.choice(N,k_mask,replace=False);ww=u[mask]-l[mask];base=actual.sum()-actual[mask].sum();rorder=rng.permutation(k_mask);gorder=np.argsort(-ww,kind='stable')
   for budget in [0,10,25,50,100,200]:
    for policy,idx in [('targeted',gorder[:budget]),('random',rorder[:budget])]:
     left=np.ones(k_mask,bool);left[idx]=False;known=base+actual[mask[idx]].sum();L=(known+l[mask[left]].sum())/N;H=(known+u[mask[left]].sum())/N;assert L<=true+1e-9 and H>=true-1e-9;sim.append(dict(comparator=comp,rep=rep,budget=budget,policy=policy,lower=L,upper=H,width=H-L,certified=int(H< -1e-10 or L>1e-10),true_difference=true))
 pd.DataFrame(out).to_csv(ROOT/'verification_width.csv',index=False);pd.DataFrame(cert).to_csv(ROOT/'certificate_possibility.csv',index=False);s=pd.DataFrame(sim);s.to_csv(ROOT/'published_mask_trials.csv',index=False);s.groupby(['comparator','budget','policy']).agg(mean_width=('width','mean'),certification_rate=('certified','mean'),true_difference=('true_difference','first')).reset_index().to_csv(ROOT/'published_mask_summary.csv',index=False)
 (ROOT/'audit.json').write_text(json.dumps(dict(seed=SEED,exhaustive_subset_checks=checks,random_trials_per_budget=1000,mask_repetitions_per_comparator=200,mask_trial_bound_checks=len(sim),input_sha256=hashlib.sha256(SRC.read_bytes()).hexdigest()),indent=2))
if __name__=='__main__':main()

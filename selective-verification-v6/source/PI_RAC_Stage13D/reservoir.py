from aggregate import diff,knots,ROOT
import pandas as pd,numpy as np
x=pd.read_csv(ROOT.parent/'PI_RAC_Stage10H/intervals.csv');x=x[(x.status=='suppressed')&(x.model=='Gradient Boosting')];out=[]
for comp in ['Safe fixed','Safe adaptive']:
 z=x[x.method=='Safe PI-RAC'].merge(x[x.method==comp],on=['group_id','period'],suffixes=('_a','_b'),validate='one_to_one');rows=list(z[['lower_a','upper_a','lower_b','upper_b']].itertuples(index=False,name=None));n=len(rows);assert n==1472
 const=0;ss={1:0.,-1:0.}
 for t in rows:
  k=knots(t);v=np.array([diff(t,y) for y in k]);
  if np.ptp(v)<1e-10:const+=1;continue
  for s in ss:ss[s]+=k[np.argmin(s*v)]
 for s in ss:out.append(dict(comparator=comp,extreme='lower' if s==1 else 'upper',unresolved=n,constant_score_rows=const,guaranteed_mean_lower=ss[s]/n,guaranteed_mean_upper=(ss[s]+100*const)/n))
pd.DataFrame(out).to_csv(ROOT/'constant_score_reservoir.csv',index=False)

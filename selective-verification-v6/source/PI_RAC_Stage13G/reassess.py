from pathlib import Path
import pandas as pd, numpy as np, hashlib, json, zipfile
root=Path(__file__).resolve().parent; base=root.parent; src=base/'PI_RAC_Stage13F1'; r=pd.read_csv(src/'decision_trials.csv.gz'); keys=['domain','pair','missing_fraction','mechanism','rep']; assert len(r)==108000 and not r.duplicated(keys+['policy','budget_fraction']).any(); p=r[r.budget_fraction.eq(0)].pivot(index=keys,columns='policy',values='first_fraction'); assert p.shape==(3600,5) and p.notna().all().all(); rows=[]
for (d,f),g in p.groupby(level=['domain','missing_fraction']):
 for q in ['random','endpoint','fixed_direction','adaptive_direction']:
  if q not in g: continue
  x=g[q]-g['range']; rows.append(dict(domain=d,missing=f,comparator=q,n=len(x),mean_saved_pp=100*x.mean(),win=(x>1e-9).mean(),tie=(abs(x)<=1e-9).mean(),loss=(x< -1e-9).mean()))
print(p.columns); out=pd.DataFrame(rows); out.to_csv(root/'paired_certification.csv',index=False); print(out.to_string(index=False)); s=r.groupby(['domain','pair','missing_fraction','policy','budget_fraction']).certified.mean().reset_index(); s.to_csv(root/'pair_certificates.csv',index=False); print(s[(s.policy=='range') & (s.budget_fraction==.75)].to_string(index=False)); c=pd.read_csv(src/'concentration.csv'); c['k90_share']=c.k90/c.n; c.to_csv(root/'concentration_review.csv',index=False); checks={}

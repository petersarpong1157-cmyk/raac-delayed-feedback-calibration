from pathlib import Path
import pandas as pd, numpy as np, matplotlib.pyplot as plt, json, hashlib, zipfile
p=Path(__file__).resolve().parent; b=p.parent
c=pd.read_csv(b/'PI_RAC_Stage13G/concentration_review.csv'); s=pd.read_csv(b/'PI_RAC_Stage13G/paired_certification.csv'); costs=pd.read_csv(b/'PI_RAC_Stage13F1/cost_results.csv'); v=pd.read_csv(b/'PI_RAC_Stage13E/verification_width.csv'); r=pd.read_csv(b/'PI_RAC_Stage13F1/decision_trials.csv.gz'); keys=['domain','pair','missing_fraction','mechanism','rep']; z=r[r.budget_fraction.eq(0)].pivot(index=keys,columns='policy',values='first_fraction'); assert z.shape==(3600,5)
for _,a in s.iterrows():
 g=z.xs((a.domain,a.missing),level=['domain','missing_fraction']); q={'fixed_direction':'fixed_direction','adaptive_direction':'adaptive_direction'}.get(a.comparator,a.comparator); assert abs(100*(g[q]-g['range']).mean()-a.mean_saved_pp)<1e-10
assert np.allclose(c.k90/c.n,c.k90_share)
print(s.comparator.unique()); print(costs[costs.budget_fraction.eq(.1)].groupby(['domain','cost_scenario'])[['optimal','random']].mean()*100)
plt.rcParams.update({'font.size':10,'axes.spines.top':False,'axes.spines.right':False,'pdf.fonttype':42})
def save(fig,n):
 fig.tight_layout(); fig.savefig(p/(n+'.png'),dpi=300,bbox_inches='tight'); fig.savefig(p/(n+'.svg'),bbox_inches='tight'); plt.close(fig)
labels=[f'{a.domain.replace("BTOS suppressed","BTOS")} — {a.pair}' for a in c.itertuples()]; fig,ax=plt.subplots(figsize=(8,4.4)); ax.barh(labels,100*c.k90_share); ax.invert_yaxis(); ax.set(xlim=(0,105),xlabel='Share of evaluation pool needed for 90% width reduction (%)'); ax.bar_label(ax.containers[0],fmt='%.2f',padding=3); save(fig,'figure1_concentration')
fig,ax=plt.subplots(figsize=(7,4));
for name,g in v.groupby('comparator'): ax.plot(g.budget,100*g.targeted_reduction,marker='o',label=name)
g=v[v.comparator.eq(v.comparator.iloc[0])]; ax.plot(g.budget,100*g.random_expected,'--',label='Uniform random expectation'); ax.set(xlabel='Successful verifications',ylabel='Identification width removed (%)',ylim=(0,105)); ax.legend(frameon=False); save(fig,'figure2_btos_budget')
t=s.pivot(index=['domain','missing'],columns='comparator',values='mean_saved_pp'); fig,ax=plt.subplots(figsize=(8,4)); t.plot.bar(ax=ax); ax.set(ylabel='Mean certificate workload savings (percentage points)',xlabel='Domain and masked fraction'); ax.tick_params(axis='x',rotation=0); ax.legend(frameon=False,fontsize=8); save(fig,'figure3_certificate_savings')
t=costs[costs.budget_fraction.eq(.1)].groupby(['domain','cost_scenario'])[['optimal','random']].mean().reset_index(); t=t[t.cost_scenario.isin(['independent','score_correlated'])]; fig,ax=plt.subplots(figsize=(8,4)); (t.set_index(['domain','cost_scenario'])[['optimal','random']]*100).plot.bar(ax=ax); ax.set(ylabel='Width removed (%)',xlabel='Domain and hypothetical cost model'); ax.tick_params(axis='x',rotation=25,labelsize=8); ax.legend(frameon=False); save(fig,'figure4_cost_sensitivity')

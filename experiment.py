import numpy as np
import pandas as pd
from sklearn.linear_model import PoissonRegressor
from sklearn.metrics import precision_recall_fscore_support
rng=np.random.default_rng(12443725)
# independent synthetic historical releases: dependency changes, churn, scan findings
X=rng.uniform(0,1,(2000,3)); y=rng.poisson(np.exp(-1+0.7*X[:,0]+0.8*X[:,1]+1.1*X[:,2]))
model=PoissonRegressor(alpha=.01).fit(X,y)
rows=[]
for i in range(1200):
 scenario=['healthy','workload','latency','recovery','security','combined'][i%6]; critical=(i//6)%2==0
 x=rng.uniform(0,.35,3) if scenario not in ['security','combined'] else rng.uniform(.65,1,3)
 v=model.predict(x.reshape(1,-1))[0]; base=rng.normal([120,.4,20],[10,.08,3],(60,3)); mu=base.mean(0); sd=base.std(0,ddof=1)
 for t in range(30):
  shift=np.array({'healthy':[0,0,0],'workload':[25,.05,0],'latency':[65,.3,4],'recovery':[10,.1,25],'security':[0,0,0],'combined':[30,.2,10]}[scenario]); ramp=min(1,(t+1)/10); obs=rng.normal(mu+shift*ramp,[10,.08,3]); z=np.maximum(0,(obs-mu)/sd); score=np.dot([.25,.15,.35],np.minimum(z,8))+.25*v
  rows.append([i,scenario,critical,t,*obs,v,score,int(scenario not in ['healthy','workload']),int(obs[0]>180 or obs[1]>1 or obs[2]>40),int(max(z)>3 or v>2),int(score>(1.35 if critical else 1.65)),int(score>1.5)])
df=pd.DataFrame(rows,columns=['release','scenario','critical','minute','latency_ms','error_pct','recovery_s','predicted_vulnerabilities','score','harmful','static','zscore','adaptive','fixed_score']); df.to_csv('/mnt/data/synthetic_release_data.csv',index=False)
# alert after two consecutive positive windows; evaluate per release
out=[]
for method in ['static','zscore','adaptive','fixed_score']:
 records=[]
 for _,g in df.groupby('release'):
  a=g[method].to_numpy(); hits=np.flatnonzero(a[1:]*a[:-1]); records.append((g.harmful.iloc[0],len(hits)>0,hits[0]+1 if len(hits) else np.nan,g.scenario.iloc[0]))
 r=pd.DataFrame(records,columns=['truth','alert','delay','scenario']); p,rec,f,_=precision_recall_fscore_support(r.truth,r.alert,average='binary'); print(method, 'precision recall f1',p,rec,f,'FPR',r.loc[r.truth==0,'alert'].mean(),'delay',r.loc[(r.truth==1)&r.alert,'delay'].median()); print(r.groupby('scenario').alert.mean().to_dict()); out.append([method,p,rec,f,r.loc[r.truth==0,'alert'].mean(),r.loc[(r.truth==1)&r.alert,'delay'].median()])
pd.DataFrame(out,columns=['method','precision','recall','f1','fpr','median_delay']).to_csv('/mnt/data/results.csv',index=False)
print(model.coef_,model.intercept_)

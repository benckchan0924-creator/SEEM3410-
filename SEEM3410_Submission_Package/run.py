import csv, math
from pathlib import Path
import numpy as np
from scipy.stats import t
from model import roster, simulate
from report import write_report

totals=np.genfromtxt('departures.csv',delimiter=',',skip_header=1,usecols=1,dtype=int)
def experiment(seeds, policies, delay=3, **inputs):
    rows=[]
    for seed in seeds:
        a,s=roster(seed,totals,**inputs)
        rows.append([simulate(a,s,delay=delay,**policy) for policy in policies])
    return np.array(rows)

# At t=4 reserve starts a queued passenger after three minutes of paid activation.
a=np.array([0.,0.,1.,1.,2.,2.,3.,3.,4.,4.])
s=np.full(10,2.)
r,starts,end=simulate(a,s,fixed_start=1,trace=True)
assert np.allclose(starts,[0,0,2,2,4,4,4,6,6,6]) and end==120
assert r[4]==46 and np.isclose(r[3],(240+46)/60)
# Force a service across the minute-46 closure, verify precise charged overrun.
a=np.array([45.9]*3)
r,starts,_=simulate(a,np.full(3,2.),fixed_start=0,trace=True)
assert r[4]==47.9 and np.allclose(starts,45.9)
pilot=range(100,124)
fixed=[dict(fixed_start=j) for j in (25,35,45)]
adaptive=[dict(threshold=j) for j in (3,6,9)]
p=experiment(pilot,fixed+adaptive)
f=p[:,:3,0].mean(0).argmin()
allowed=[j for j in range(3,6) if abs((p[:,j,3]-p[:,f,3]).mean())<=.20]
k=min(allowed or range(3,6),key=lambda j:p[:,j,0].mean())
policies=[fixed[f],adaptive[k-3]]
sd=(p[:,k,0]-p[:,f,0]).std(ddof=1)
n=max(60,math.ceil((t.ppf(.975,23)*sd/.40)**2))
scenarios={'Reference':{},'Diffuse peak':{'peak':.25},'Manual share 6.6%':{'share':.066},'Service +20%':{'speed':1.2},'Delay 8 min':{'delay':8}}
results={name:experiment(range(10000,10000+n),policies,**params) for name,params in scenarios.items()}
def summary(v):
    d=v[:,1,0]-v[:,0,0]
    h=t.ppf(.975,n-1)*d.std(ddof=1)/math.sqrt(n)
    return [*v[:,:,0].mean(0),d.mean(),d.mean()-h,d.mean()+h,(v[:,1,3]-v[:,0,3]).mean()]
with open('results.csv','w') as out:
    w=csv.writer(out);w.writerow(['scenario','seed','policy','mean_min','p90_min','util_pct','hours','reserve_min','first_open_min'])
    for name,v in results.items():
        for i,row in enumerate(v):
            for j,metrics in enumerate(row): w.writerow([name,10000+i,['fixed','adaptive'][j],*metrics])
print(n,policies,{s:summary(v) for s,v in results.items()})
frontier=[(b,experiment(range(10000,10000+n),[dict(q,budget=b) for q in policies],peak=.25)) for b in (32,40,48,56,64)]
write_report(results,summary,p,policies,n,totals,frontier)

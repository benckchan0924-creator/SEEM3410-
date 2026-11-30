import csv
import numpy as np
from scipy.stats import t
import model

def bounds(x):
    h=t.ppf(.975,len(x)-1)*x.std(ddof=1)/np.sqrt(len(x))
    return x.mean(),x.mean()-h,x.mean()+h

def followup(totals):
    rows=[]
    for seed in range(40000,40512):
        arrivals,service=model.roster(seed,totals)
        triplet=[]
        for key,hold in [(dict(fixed_start=45),12),(dict(threshold=15),30),(dict(threshold=6),12)]:
            model.MIN_OPEN=hold
            try: triplet.append(model.simulate(arrivals,service,**key))
            finally: model.MIN_OPEN=12
        rows.append(triplet)
    v=np.array(rows)
    with open('confirmation.csv','w') as f:
        w=csv.writer(f);w.writerow(['seed','policy','wait_min','p90','util_pct','paid_h','reserve_min','first_ready_min'])
        for i,r in enumerate(v):
            for name,m in zip(['fixed45','queue15','queue6'],r):w.writerow([40000+i,name,*m])
    return v
if __name__=='__main__':
    v=followup(np.genfromtxt('departures.csv',delimiter=',',usecols=1,skip_header=1,dtype=int))
    for j in (1,2):
        print(v[:,j,0].mean(),bounds(v[:,j,0]-v[:,0,0]),bounds(60*(v[:,j,3]-v[:,0,3])))

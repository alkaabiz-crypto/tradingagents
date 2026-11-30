import numpy as np, pandas as pd, sys
exec(open('port2.py').read().split("print('daily corr")[0])
dC=C.resample('D').last().ffill().diff().fillna(0); dC=dC[dC.index.dayofweek<5]
rng=np.random.default_rng(0)
def mc(cols,yrs=3,n=2000,blk=20):
    x=dC[cols].sum(axis=1).values; L=252*yrs; out=[]
    for _ in range(n):
        st=rng.integers(0,len(x)-blk,L//blk+1); path=np.concatenate([x[s:s+blk] for s in st])[:L]; e=np.cumsum(path); out.append((np.maximum.accumulate(np.maximum(e,0))-e).max())
    out=np.array(out); return np.percentile(out,50),np.percentile(out,90),np.percentile(out,95),np.percentile(out,99)
for combo in [['D 2-signal dip','W Turnaround Tue'],['B %R2-80 calm 5d','W Turnaround Tue'],['D 2-signal dip','U USTEC %R5-90'],['D 2-signal dip','B %R2-80 calm 5d'],['D 2-signal dip','W Turnaround Tue','U USTEC %R5-90']]:
    print(' + '.join(c.split()[0] for c in combo),'3-yr drop median/90/95/99%%: %.0f / %.0f / %.0f / %.0f'%mc(combo),flush=True)

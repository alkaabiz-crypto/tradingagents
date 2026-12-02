import pandas as pd, numpy as np, guard as G, crash
from crash import run, WARN, idx
real=(WARN['curve2_24m']|WARN['hike1']).values; rng=np.random.default_rng(1); res=[]
for k in range(40):
    sh=int(rng.integers(500,len(idx)-500)); WARN['_rand']=pd.Series(np.roll(real,sh),index=idx)  # same on/off pattern, random time
    ss=[G.st(run(('_rand',),False,p,start='1990-01-02',end='2012-01-01',N=20),'1990-01-01','2012-01-01') for p in ('natural','high_first')]
    res.append(min(s['drop'] for s in ss))
res=np.array(res); print('random-timed warnings: share with 1990-2011 drop under $700:',(res>-700).mean(),'median drop',np.median(res))

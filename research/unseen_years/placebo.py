import pandas as pd, numpy as np, guard as G
from stop_test import run, home
real={}; rnd=[]
P=run('IWD',{'stop':3.0,'ne':0},home,'natural')
for a,b in (('1990-01-01','2012-01-01'),('2012-01-01','2024-01-01'),('2024-01-01','2026-12-01')): real[a]=G.st(P,a,b)
for sd in range(40):
    import dcad; 
    Q=run('IWD',{'stop':3.0,'ne':0,'placebo':sd},home,'natural')
    rnd.append({a:G.st(Q,a,b) for a,b in (('1990-01-01','2012-01-01'),('2012-01-01','2024-01-01'),('2024-01-01','2026-12-01'))})
for a in real:
    py=[r[a]['per_yr'] for r in rnd]; dd=[r[a]['drop'] for r in rnd]
    print(a,'real',real[a]['per_yr'],real[a]['drop'],'| random per_yr median',np.median(py),'beat real',np.mean(np.array(py)>=real[a]['per_yr']),'| random drop median',np.median(dd))

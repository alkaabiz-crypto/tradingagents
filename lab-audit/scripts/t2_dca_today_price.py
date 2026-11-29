import numpy as np, pandas as pd, sys, lib, lib2
p=sys.argv[1]; cfg=eval(sys.argv[2]); ext=(None,0.0,0.0,float(sys.argv[3]) if len(sys.argv)>3 else 0.0,'none','none')
lib2.init(p); M=lib.M
(r,rec)=lib2.one(cfg,'2012-01-01','2026-12-01',ext,cap=1e6,nrec=50000)
R=pd.DataFrame(rec,columns=['i0','i1','pnl','k','worst']); t=pd.to_datetime(M['t'],unit='m')
R['t0']=t[R.i0.astype(int)]; R['t1']=t[R.i1.astype(int)]; px0=M['c'][R.i0.astype(int)]; now=M['c'][-1]
R['f']=now/px0; R['spnl']=R.pnl*R.f; R['sworst']=R.worst*R.f
def stats(x,col,wcol):
    eq=x[col].cumsum(); peak=eq.cummax().shift().fillna(0).clip(lower=0)
    dd=min((eq-eq.cummax()).min(), (eq.shift().fillna(0)+x[wcol]-np.maximum(peak,eq.shift().fillna(0))).min())
    yrs=(x.t1.iloc[-1]-x.t0.iloc[0]).days/365.25
    return f'{x[col].sum():+.0f} ({x[col].sum()/yrs:+.0f}/yr) drop {dd:.0f} n {len(x)} win {100*(x[col]>0).mean():.0f}%'
print(p,cfg,'engine drop(real px, incl floating):',round(r[1]))
for a,b in (('2012','2023'),('2024','2026')):
    x=R[(R.t0>=a)&(R.t0<str(int(b)+1))]
    print(f' {a}-{b} real px: {stats(x,"pnl","worst")} | at today px: {stats(x,"spnl","sworst")}')
print(' by year (today px):',R.groupby(R.t1.dt.year).spnl.sum().round(0).to_dict())

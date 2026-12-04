# Run 3 round 12: keep the 3-down split EA under $400 worst drop at Exness MIN lots.
# Per-order notional at min lot: US500 0.14 lot ~ $1,020, USTEC 0.05 lot ~ $1,250 (2-2.5x the $500 half). Others: $500 assumed (min lots unverified).
import numpy as np, pandas as pd, sys
src=open('r3l.py').read().split("report('candidate'")[0]; exec(src)
exec(open('r3m.py').read().split("for name,kw in")[0].split("exec(src)")[1])
SC={'SPXUSD':1020/500,'NSXUSD':1250/500}
def combo3(f,cap=99,us='split',tp_single=0.4):
    A=f(0.3); B=f(0.8); C=f(tp_single)
    key=pd.concat([A[['day','m','sev']],B[['day','m','sev']]]).drop_duplicates(['day','m']).reset_index(drop=True)
    key['o']=key.m.map(ORDER); key['rk']=key.sort_values('o').groupby('day').cumcount()+1; ok=set(map(tuple,key[key.rk<=cap][['day','m']].values))
    sel=lambda T: T[[ (d,m) in ok for d,m in zip(T.day,T.m)]].copy()
    a=sel(A); b=sel(B); c=sel(C)
    a['pnl']=a.pnl*0.5*a.m.map(lambda m:SC.get(m,1.0)); b['pnl']=b.pnl*0.5*b.m.map(lambda m:SC.get(m,1.0)); c['pnl']=c.pnl*0.5*c.m.map(lambda m:SC.get(m,1.0))
    US=['SPXUSD','NSXUSD']
    if us=='split': parts=[a,b]
    elif us=='single': parts=[a[~a.m.isin(US)],b[~b.m.isin(US)],c[c.m.isin(US)]]          # one min-lot order on US500/USTEC at TP tp_single
    elif us=='quick_only': parts=[a[~a.m.isin(US)],b[~b.m.isin(US)],a[a.m.isin(US)]]
    elif us=='off': parts=[a[~a.m.isin(US)],b[~b.m.isin(US)]]
    elif us=='spx_only': parts=[a[a.m!='NSXUSD'],b[b.m!='NSXUSD']]
    return pd.concat(parts).sort_values('date')
for cap in (99,2,1):
    for us in ('split','single','quick_only','spx_only','off'):
        report(f'cap{cap} US {us}',combo3(mins,cap,us),combo3(dailies,cap,us))

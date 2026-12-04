# Round 14a: per-index weakness + "pause index if its own trailing 12-month P&L < 0" rule. Real min-lot sizing (US500/USTEC/JP225 single TP0.4, GER40 off, others $500 split).
import numpy as np, pandas as pd
src=open('r3o.py').read().split("US=['SPXUSD'")[0]; exec(src)
US=['SPXUSD','NSXUSD']; SI=US+['JPXJPY']; OFF=['GRXEUR']
M=build(mins,SI,OFF); Dd=build(dailies,SI,OFF)
print(M.columns.tolist())
for T,lab in ():# ((Dd,'1990-2011'),(M,'2012-26')):
    T=T.copy(); T['y']=pd.DatetimeIndex(T.date).year
    print(lab); print(T.pivot_table(index='y',columns='m',values='pnl',aggfunc='sum').round(0).fillna(0).astype(int).tail(16 if lab=='2012-26' else 22).to_string())
def pause(T,look=365,thr=0.0):
    T=T.sort_values('date').reset_index(drop=True); T['d0']=pd.DatetimeIndex(T.day); T['d1']=pd.DatetimeIndex(T.date); keep=[]
    for m,g in T.groupby('m'):
        for i,r in g.iterrows():
            past=g[(g.d1<r.d0)&(g.d1>=r.d0-pd.Timedelta(days=look))]
            if len(past)>=3 and past.pnl.sum()<thr: continue
            keep.append(i)
    return T.loc[keep].sort_values('date')
report('base',M,Dd)
for look in (182,365,730):
    report(f'pause {look}d',pause(M,look),pause(Dd,look))

# Round 14c: US500 weekend dip: buy Friday close after a down week (optionally >200d), exit Monday close (or Mon TP 0.3 ATR intraday). 0.14 lot, cost 0.6 pt round trip. Daily ^GSPC.
import numpy as np, pandas as pd, wsearch as W, sigs
X=W.d['^GSPC'].rename(columns=str.title); X.index=pd.DatetimeIndex(X.index)
c=X.Close; a=sigs.atr(X); s200=c.rolling(200).mean()
wd=X.index.dayofweek; L=0.14; cost=0.6
rows=[]
idx=X.index
for i in range(205,len(X)-1):
    if wd[i]!=4 or wd[i+1]!=0: continue
    j=i-5 if i>=5 else None
    wk=c.iloc[i]/c.iloc[i-5]-1
    rows.append(dict(d=idx[i],wk=wk,up=c.iloc[i]>s200.iloc[i],pts=c.iloc[i+1]-c.iloc[i],tp=min(c.iloc[i+1]-c.iloc[i],0.3*a.iloc[i]) if X.High.iloc[i+1]-c.iloc[i]<0.3*a.iloc[i] else 0.3*a.iloc[i]))
R=pd.DataFrame(rows); R['y']=R.d.dt.year
def st(m,col):
    T=R[m]; pnl=(T[col]-cost)*L; eras=[(1990,2012),(2012,2020),(2020,2024),(2024,2027)]
    out=[]
    for a_,b_ in eras:
        q=pnl[(T.y>=a_)&(T.y<b_)]; eq=q.cumsum(); dd=(eq-eq.cummax()).min() if len(q) else 0
        out.append(f'n{len(q)} w{(q>0).mean():.2f} {q.sum()/(b_-a_ if b_<2027 else 2.9):+.0f}/yr dd{dd:.0f}')
    return ' | '.join(out)
for name,m in (('all Fridays',R.wk==R.wk),('down week',R.wk<0),('down week >200d',(R.wk<0)&R.up),('week<-2% >200d',(R.wk<-0.02)&R.up)):
    for col in ('pts','tp'): print(f'{name:18s} {col:3s}',st(m,col))

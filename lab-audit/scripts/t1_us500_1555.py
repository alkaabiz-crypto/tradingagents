# Plan A US500 10-day low: backtest (16:00 close) vs what the EA does (15:55 NY price), on histdata 1-min SPX (NY tz fixed)
import numpy as np, pandas as pd
from load import load_hd, ny
X=load_hd('SPXUSD'); L=ny(X); hm=L.hour*60+L.minute; d=L.tz_localize(None).normalize()
def px_at(minute):  # close of the bar that ends at `minute` (bar starting minute-1)
    m=hm==minute-1; return pd.Series(X.c.values[m],index=d[m]).groupby(level=0).last()
p1555=px_at(955); p1600=px_at(960); p1610=px_at(970)
j=pd.concat([p1555,p1600,p1610],axis=1,keys=['a','b','c']).dropna(); j=j[j.index.dayofweek<5]
def leg(c,lot=0.28,spr=0.40):
    sig=(c<=c.rolling(10).min()).values; pos=np.zeros(len(c)); left=0
    for i in range(len(c)):
        if sig[i]: left=3
        pos[i]=1 if left>0 else 0; left-=1 if left>0 else 0
    p=pd.Series(pos,index=c.index).shift().fillna(0)
    r=p*c.diff().fillna(0)*lot-(p.diff()>0)*spr*lot
    sc=r*(c.iloc[-1]/c.shift().bfill())  # same trades at today's price level
    return r,sc
for nm in ('a','b','c'):
    r,sc=leg(j[nm])
    out=[{'a':'15:55 (EA)','b':'16:00 close (backtest)','c':'16:10'}[nm]]
    for a,b in (('2012','2023'),('2024','2026')):
        for lab,x in (('real',r),('today-px',sc)):
            y=x.loc[a:b]; eq=y.cumsum(); yrs=(y.index[-1]-y.index[0]).days/365.25
            out.append(f'{a}-{b} {lab} {y.sum()/yrs:+.0f}/yr drop {(eq-eq.cummax()).min():.0f}')
    print(' | '.join(out))

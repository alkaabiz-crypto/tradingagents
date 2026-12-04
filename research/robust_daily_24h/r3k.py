# Run 3 round 10: when several indices fire 3-down on the same day, keep only the n with the biggest 3-day drop in ATR units. 3-down TP 0.4, stop 3.
import numpy as np, pandas as pd, wmin_grid as G, wmin_union as U, wsearch as W, wport2 as P, intra, sigs
def dropatr(D): c=D.Close; return ((c.shift(3)-c)/sigs.atr(D)).values
M=[]
for p in G.MK:
    z,D=G.load(p); R=U.run([('downN',3)],p,0.4,3.0); di=z['di'][R.i0.astype(int)]; R['day']=D.index.values[di]; R['sev']=dropatr(D)[di]; M.append(R)
M=pd.concat(M).reset_index(drop=True)
Dd=[]
for m in ['^GSPC','^NDX','^GDAXI','^FTSE','^N225','^FCHI','^AXJO','^HSI']:
    X=W.d[m]; D=X.rename(columns=str.title); s=sigs.make(('downN',3),D,None); px=X.close.iloc[-1]; lot=1000/px; cost=P.CP[m]/100*px
    b=dict(sig='pre',sigarr=s,dirm='long',win='once',step=1.0,stepm=1.0,ne=0,lots=[lot],tp=0.4,stop=3.0,exit='none',addm=1,spread=cost*0.75,slip=cost*0.25)
    r,R=W.dcad.replay(X,b,W.vix,start=P.ST.get(m,'1990-01-02'),end='2012-01-01',path='high_first'); di=(R.i0.astype(int)//4).values; R['day']=X.index.values[di]; R['sev']=dropatr(D)[di]; Dd.append(R)
Dd=pd.concat(Dd).reset_index(drop=True); Dd['date']=pd.DatetimeIndex(Dd.date)
def pick(T,n,how):
    T=T.copy(); T['rk']=T.groupby('day').sev.rank(ascending=(how=='mild'),method='first'); return T[T.rk<=n]
for how in ('weak','mild'):
    for n in (99,3,2,1):
        if n==99 and how=='mild': continue
        a=W.stats(pick(Dd,n,how).sort_values('date'),'1990-01-01','2012-01-01'); s=intra.st(pick(M,n,how).sort_values('date')[['date','pnl']])
        print(f'{how} top{n}: 1990-2011 n{a[0]} {a[2]:+.0f}/yr dd{a[3]:.0f} |',' | '.join(f'n{x[0]} {x[2]:+.0f}/yr dd{x[3]:.0f}' for x in s),flush=True)

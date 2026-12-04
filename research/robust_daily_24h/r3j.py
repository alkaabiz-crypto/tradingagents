# Run 3 round 9: loss guard. After a 3-down trade (TP 0.4, stop 3) on an index closes at a loss, skip new trades on that index for N calendar days.
import numpy as np, pandas as pd, wmin_grid as G, wmin_union as U, wsearch as W, wport2 as P, intra, sigs
M=[]
for p in G.MK:
    z,D=G.load(p); R=U.run([('downN',3)],p,0.4,3.0); R['t0']=pd.to_datetime(z['t'][R.i0.astype(int)],unit='m'); R['m']=p; M.append(R)
M=pd.concat(M)
Dd=[]
for m in ['^GSPC','^NDX','^GDAXI','^FTSE','^N225','^FCHI','^AXJO','^HSI']:
    X=W.d[m]; D=X.rename(columns=str.title); s=sigs.make(('downN',3),D,None); px=X.close.iloc[-1]; lot=1000/px; cost=P.CP[m]/100*px
    b=dict(sig='pre',sigarr=s,dirm='long',win='once',step=1.0,stepm=1.0,ne=0,lots=[lot],tp=0.4,stop=3.0,exit='none',addm=1,spread=cost*0.75,slip=cost*0.25)
    r,R=W.dcad.replay(X,b,W.vix,start=P.ST.get(m,'1990-01-02'),end='2012-01-01',path='high_first'); R['t0']=X.index.values[(R.i0.astype(int)//4)]; R['m']=m; Dd.append(R)
Dd=pd.concat(Dd); Dd['date']=pd.DatetimeIndex(Dd.date); Dd['t0']=pd.DatetimeIndex(Dd.t0)
def guard(T,N):
    keep=[]
    for m,g in T.sort_values('t0').groupby('m'):
        until=pd.Timestamp('1900-01-01')
        for i,r in g.iterrows():
            if r.t0<until: continue
            keep.append(i)
            if r.pnl<0: until=r.date+pd.Timedelta(days=N)
    return T.loc[keep]
M=M.reset_index(drop=True); Dd=Dd.reset_index(drop=True)
for N in (0,5,10,20,40):
    a=W.stats(guard(Dd,N).sort_values('date'),'1990-01-01','2012-01-01') if N else W.stats(Dd.sort_values('date'),'1990-01-01','2012-01-01')
    s=intra.st((guard(M,N) if N else M).sort_values('date')[['date','pnl']])
    print(f'pause {N}d: 1990-2011 {a[2]:+.0f}/yr dd{a[3]:.0f} |',' | '.join(f'{x[2]:+.0f}/yr dd{x[3]:.0f}' for x in s),flush=True)

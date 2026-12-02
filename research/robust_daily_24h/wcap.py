import pandas as pd, numpy as np, wmin_grid as G, wmin_union as U, wsearch as W, wport2 as P, sigs, intra
def minute_trades(specs,tp):
    out=[]
    for p in G.MK:
        z,D=G.load(p); R=U.run(specs,p,tp,3.0); R['t0']=pd.to_datetime(z['t'][R.i0.astype(int)],unit='m'); R['t1']=R.date; R['m']=p; out.append(R)
    return pd.concat(out)
def daily_trades(specs,tp):
    out=[]; d=W.d
    for m in ['^GSPC','^NDX','^GDAXI','^FTSE','^N225','^FCHI','^AXJO','^HSI']:
        X=d[m]; D=X.rename(columns=str.title); s=np.zeros(len(D))
        for sp in specs: s=np.maximum(s,sigs.make(sp,D,None))
        px=X.close.iloc[-1]; lot=0.14*d['^GSPC'].close.iloc[-1]/px; cost=P.CP[m]/100*px
        b=dict(sig='pre',sigarr=s,dirm='long',win='once',step=1.0,stepm=1.0,ne=0,lots=[lot],tp=tp,stop=3.0,exit='none',addm=1,spread=cost*0.75,slip=cost*0.25)
        r,R=W.dcad.replay(X,b,W.vix,start=P.ST.get(m,'1990-01-02'),end='2012-01-01',path='high_first'); R['t1']=pd.DatetimeIndex(R.date); R['t0']=X.index.values[(R.i0.astype(int)//4)]; R['date']=R.t1; R['m']=m; out.append(R)
    return pd.concat(out)
def cap(R,k):
    R=R.sort_values('t0'); keep=[]; open_=[]
    for idx,row in R.iterrows():
        open_=[e for e in open_ if e>row.t0]
        if len(open_)<k: keep.append(idx); open_.append(row.t1)
    return R.loc[keep]
for name,specs in (('3down',[('downN',3)]),('3down|rsi4|wr10',[('downN',3),('rsi',4,25),('wr',10,80)])):
    M=minute_trades(specs,0.3).reset_index(drop=True); Dd=daily_trades(specs,0.3).reset_index(drop=True)
    for k in (99,4,3,2):
        a=W.stats(cap(Dd,k).sort_values('date'),'1990-01-01','2012-01-01'); s=intra.st(cap(M,k)[['date','pnl']].sort_values('date'))
        print(f'{name} max {k} open: 1990-2011 n{a[0]} w{a[1]} {a[2]:+.0f}/yr dd{a[3]:.0f} |',' | '.join(f'n{x[0]} w{x[1]} {x[2]:+.0f}/yr dd{x[3]:.0f}' for x in s),flush=True)

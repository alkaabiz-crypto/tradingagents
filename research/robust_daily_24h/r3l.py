# Run 3 round 11: real-money candidate = 3-down on 8 indices, max 2 new signals per day (biggest 3-day ATR drop first), each split half TP 0.3 / half TP 0.8, stop 3.
# Random check: same per-day counts on random up-trend days, same exits.
import numpy as np, pandas as pd, wmin_grid as G, wmin_union as U, wsearch as W, wport2 as P, intra, sigs
MD={'SPXUSD':'^GSPC','NSXUSD':'^NDX','GRXEUR':'^GDAXI','UKXGBP':'^FTSE','JPXJPY':'^N225','FRXEUR':'^FCHI','AUXAUD':'^AXJO','HKXHKD':'^HSI'}
def dropatr(D): c=D.Close; return ((c.shift(3)-c)/sigs.atr(D)).values
def mins(tp,pl=None):
    out=[]
    for p in G.MK:
        z,D=G.load(p); R=U.run([('downN',3)],p,tp,3.0,placebo=pl); di=z['di'][R.i0.astype(int)]; R['day']=D.index.values[di]; R['sev']=dropatr(D)[di]; R['m']=p; out.append(R)
    return pd.concat(out).reset_index(drop=True)
def dailies(tp,pl=None):
    out=[]
    for p,m in MD.items():
        X=W.d[m]; D=X.rename(columns=str.title); s=sigs.make(('downN',3),D,None)
        if pl is not None:
            up=(D.Close>D.Close.rolling(200).mean()).values; rng=np.random.default_rng(pl); k=int(s.sum()); s=np.zeros(len(s)); s[rng.choice(np.where(up)[0],k,replace=False)]=1
        px=X.close.iloc[-1]; lot=1000/px; cost=P.CP[m]/100*px
        b=dict(sig='pre',sigarr=s,dirm='long',win='once',step=1.0,stepm=1.0,ne=0,lots=[lot],tp=tp,stop=3.0,exit='none',addm=1,spread=cost*0.75,slip=cost*0.25)
        r,R=W.dcad.replay(X,b,W.vix,start=P.ST.get(m,'1990-01-02'),end='2012-01-01',path='high_first'); di=(R.i0.astype(int)//4).values; R['day']=X.index.values[di]; R['sev']=dropatr(D)[di]; R['m']=p; out.append(R)
    T=pd.concat(out).reset_index(drop=True); T['date']=pd.DatetimeIndex(T.date); return T
def combo(f,pl=None,cap=2):
    A=f(0.3,pl); B=f(0.8,pl)
    key=pd.concat([A[['day','m','sev']],B[['day','m','sev']]]).drop_duplicates(['day','m'])
    key['rk']=key.groupby('day').sev.rank(ascending=False,method='first'); ok=set(map(tuple,key[key.rk<=cap][['day','m']].values))
    sel=lambda T: T[[ (d,m) in ok for d,m in zip(T.day,T.m)]].assign(pnl=lambda x:x.pnl*0.5)
    return pd.concat([sel(A),sel(B)]).sort_values('date')
def report(name,T,old):
    a=W.stats(old,'1990-01-01','2012-01-01'); s=intra.st(T[['date','pnl']])
    print(f'{name:14s} 1990-2011 {a[2]:+.0f}/yr dd{a[3]:.0f} w{a[1]} |',' | '.join(f'n{x[0]} w{x[1]} {x[2]:+.0f}/yr dd{x[3]:.0f}' for x in s),flush=True)
report('candidate',combo(mins),combo(dailies))
for k in range(5): report(f'random {k}',combo(mins,pl=100+k),combo(dailies,pl=100+k))

# Run 3 round 4: global breadth dip for US500/USTEC. Count of the 6 non-US indices (they close before New York) with 2+ down closes today;
# buy US index at 15:55 NY if count >= k and US above 200d (no US down condition, or with US down today). TP 0.3/0.4 ATR, stop 3.
import numpy as np, pandas as pd, sigs, wmin_union as U, wmin_grid as G, wsearch as W, wport2 as P
from wmin_full import st3
NU=['^GDAXI','^FTSE','^N225','^FCHI','^AXJO','^HSI']
cnt=sum(((W.d[m].close<W.d[m].close.shift())&(W.d[m].close.shift()<W.d[m].close.shift(2))).astype(int) for m in NU).fillna(0)  # 2 down closes, per local date
_r=sigs.raw
def xraw(spec,D):
    if spec[0]!='br': return _r(spec,D)
    c=cnt.reindex(D.index).fillna(0); x=c>=spec[1]
    if spec[2]: x=x&(D.Close<D.Close.shift())
    return x
sigs.raw=xraw
def drun(m,spec,tp,placebo=None):
    X=W.d[m]; D=X.rename(columns=str.title); s=sigs.make(spec,D,None)
    if placebo is not None:
        up=(D.Close>D.Close.rolling(200).mean()).values; rng=np.random.default_rng(placebo); k=int(s.sum()); s=np.zeros(len(s)); s[rng.choice(np.where(up)[0],k,replace=False)]=1
    px=X.close.iloc[-1]; lot=1000/px; cost=P.CP[m]/100*px
    b=dict(sig='pre',sigarr=s,dirm='long',win='once',step=1.0,stepm=1.0,ne=0,lots=[lot],tp=tp,stop=3.0,exit='none',addm=1,spread=cost*0.75,slip=cost*0.25)
    r,R=W.dcad.replay(X,b,W.vix,start='1991-01-02',end='2012-01-01',path='high_first'); return R
for spec in (('br',3,False),('br',4,False),('br',3,True),('br',4,True),('downN',3)):
    for tp in (0.3,0.4):
        A=pd.concat([U.run([spec],p,tp,3.0) for p in ('SPXUSD','NSXUSD')]).sort_values('date'); s=st3(A)
        pl=[st3(pd.concat([U.run([spec],p,tp,3.0,placebo=k) for p in ('SPXUSD','NSXUSD')]).sort_values('date')) for k in range(5)]
        a=W.stats(pd.concat([drun(m,spec,tp) for m in ('^GSPC','^NDX')]).sort_values('date'),'1991-01-01','2012-01-01')
        print(spec,tp,f'1991-2011 n{a[0]} w{a[1]} {a[2]:+.0f}/yr dd{a[3]:.0f} |',' | '.join(f'n{x[0]} w{x[1]} {x[2]:+.0f}/yr dd{x[3]:.0f}' for x in s),'| rnd',[round(np.median([q[j][2] for q in pl])) for j in range(3)],flush=True)

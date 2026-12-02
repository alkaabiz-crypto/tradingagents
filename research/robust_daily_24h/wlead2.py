import numpy as np, pandas as pd, wlead as L, wsearch as W, wport2 as P, sigs, wmin_grid as G
from wmin_full import st3
import builtins
# baseline: plain 2-down (no US condition) on same 6 markets, minute
for tp in (0.3,0.5):
    A=pd.concat([__import__('wmin_union').run([('downN',2)],p,tp,3.0) for p in L.MK]).sort_values('date'); s=st3(A)
    print(f'plain 2-down TP{tp}:',' | '.join(f'n{x[0]} w{x[1]} {x[2]:+.0f}/yr dd{x[3]:.0f}' for x in s),flush=True)
M={'GRXEUR':'^GDAXI','UKXGBP':'^FTSE','JPXJPY':'^N225','FRXEUR':'^FCHI','AUXAUD':'^AXJO','HKXHKD':'^HSI'}
def drun(kind,tp,placebo=None):
    out=[]
    for m in M.values():
        X=W.d[m]; D=X.rename(columns=str.title); s=L.sig(D,kind)
        if placebo is not None:
            up=(D.Close>D.Close.rolling(200).mean()).values; rng=np.random.default_rng(placebo); k=int(s.sum()); s=np.zeros(len(s)); s[rng.choice(np.where(up)[0],k,replace=False)]=1
        px=X.close.iloc[-1]; lot=0.14*W.d['^GSPC'].close.iloc[-1]/px; cost=P.CP[m]/100*px
        b=dict(sig='pre',sigarr=s,dirm='long',win='once',step=1.0,stepm=1.0,ne=0,lots=[lot],tp=tp,stop=3.0,exit='none',addm=1,spread=cost*0.75,slip=cost*0.25)
        r,R=W.dcad.replay(X,b,W.vix,start=P.ST.get(m,'1990-01-02'),end='2012-01-01',path='high_first'); out.append(R)
    return pd.concat(out).sort_values('date')
for kind in ('dn2_usup',):
    for tp in (0.3,0.5):
        a=W.stats(drun(kind,tp),'1990-01-01','2012-01-01'); rn=np.median([W.stats(drun(kind,tp,placebo=k),'1990-01-01','2012-01-01')[2] for k in range(5)])
        print(f'{kind} TP{tp} 1990-2011 daily: n{a[0]} w{a[1]} {a[2]:+.0f}/yr dd{a[3]:.0f} random {rn:+.0f}',flush=True)

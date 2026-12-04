# Run 3 round 7: 3-part exit on 3-down (thirds: TP 0.3 / TP 0.8 / hold to first close above prior high, stop 3 ATR on all) vs 2-part (0.3/0.8).
import numpy as np, pandas as pd, wmin_grid as G, wsearch as W, wport2 as P, intra, sigs
def mpart(tp,ex):
    return pd.concat([G.run((('downN',3),None,tp,3.0,ex,'once'),p) for p in G.MK])
def dpart(tp,ex):
    out=[]
    for m in ['^GSPC','^NDX','^GDAXI','^FTSE','^N225','^FCHI','^AXJO','^HSI']:
        X=W.d[m]; D=X.rename(columns=str.title); s=sigs.make(('downN',3),D,None); px=X.close.iloc[-1]; lot=0.14*W.d['^GSPC'].close.iloc[-1]/px; cost=P.CP[m]/100*px
        b=dict(sig='pre',sigarr=s,dirm='long',win='once',step=1.0,stepm=1.0,ne=0,lots=[lot],tp=tp,stop=3.0,exit=ex,addm=1,spread=cost*0.75,slip=cost*0.25)
        r,R=W.dcad.replay(X,b,W.vix,start=P.ST.get(m,'1990-01-02'),end='2012-01-01',path='high_first'); out.append(R)
    return pd.concat(out)
parts={'q':(0.3,'none'),'b':(0.8,'none'),'s':(3.0,'sigoff')}
Mm={k:mpart(*v) for k,v in parts.items()}; Dd={k:dpart(*v) for k,v in parts.items()}
for name,ks in (('2-part q+b',['q','b']),('3-part q+b+s',['q','b','s']),('s alone',['s'])):
    w=1/len(ks); A=pd.concat([Mm[k].assign(pnl=Mm[k].pnl*w) for k in ks]).sort_values('date'); B=pd.concat([Dd[k].assign(pnl=Dd[k].pnl*w) for k in ks]).sort_values('date')
    a=W.stats(B,'1990-01-01','2012-01-01'); s=intra.st(A[['date','pnl']])
    print(f'{name:14s} 1990-2011 {a[2]:+.0f}/yr dd{a[3]:.0f} w{a[1]} |',' | '.join(f'w{x[1]} {x[2]:+.0f}/yr dd{x[3]:.0f}' for x in s),flush=True)

# Run 2: calendar dips on 8 indices. opex: down day Mon-Thu in the week of the 3rd Friday; mon2: Monday down after a down Friday; nonopex: down day in other weeks.
import numpy as np, pandas as pd, sigs, wmin_union as U, wmin_grid as G, wsearch as W, wport2 as P
from wmin_full import st3
_raw=sigs.raw
def craw(spec,D):
    k=spec[0]
    if not k.startswith('c_'): return _raw(spec,D)
    c=D.Close; dn=c<c.shift(); idx=D.index
    fri3=pd.Series(idx,index=idx).apply(lambda d: (d+pd.offsets.Week(weekday=4)) if d.weekday()!=4 else d)
    opex=pd.Series([(f.day>=15)&(f.day<=21) for f in fri3],index=idx)&(idx.weekday<4)
    if k=='c_opex': return dn&opex
    if k=='c_nonopex': return dn&~opex&(idx.weekday<4)
    if k=='c_mon2': return dn&(idx.weekday==0)&dn.shift(1,fill_value=False)
    if k=='c_opex2': return dn&dn.shift(1,fill_value=False)&opex
sigs.raw=craw
def drun(spec,tp,placebo=None):
    out=[]
    for m in ['^GSPC','^NDX','^GDAXI','^FTSE','^N225','^FCHI','^AXJO','^HSI']:
        X=W.d[m]; D=X.rename(columns=str.title); s=sigs.make(spec,D,None)
        if placebo is not None:
            up=(D.Close>D.Close.rolling(200).mean()).values; rng=np.random.default_rng(placebo); k=int(s.sum()); s=np.zeros(len(s)); s[rng.choice(np.where(up)[0],k,replace=False)]=1
        px=X.close.iloc[-1]; lot=0.14*W.d['^GSPC'].close.iloc[-1]/px; cost=P.CP[m]/100*px
        b=dict(sig='pre',sigarr=s,dirm='long',win='once',step=1.0,stepm=1.0,ne=0,lots=[lot],tp=tp,stop=3.0,exit='none',addm=1,spread=cost*0.75,slip=cost*0.25)
        r,R=W.dcad.replay(X,b,W.vix,start=P.ST.get(m,'1990-01-02'),end='2012-01-01',path='high_first'); out.append(R)
    return pd.concat(out).sort_values('date')
for sp in (('c_opex',),('c_nonopex',),('c_opex2',),('c_mon2',)):
    for tp in (0.3,0.5):
        A=pd.concat([U.run([sp],p,tp,3.0) for p in G.MK]).sort_values('date'); s=st3(A)
        pl=[st3(pd.concat([U.run([sp],p,tp,3.0,placebo=800+k) for p in G.MK]).sort_values('date')) for k in range(5)]
        a=W.stats(drun(sp,tp),'1990-01-01','2012-01-01'); ra=np.median([W.stats(drun(sp,tp,placebo=k),'1990-01-01','2012-01-01')[2] for k in range(3)])
        print(f'{sp[0]:10s} TP{tp}: 1990-2011 n{a[0]} w{a[1]} {a[2]:+.0f}/yr dd{a[3]:.0f} (rnd {ra:+.0f}) |',' | '.join(f'n{x[0]} w{x[1]} {x[2]:+.0f}/yr dd{x[3]:.0f}' for x in s),'| rnd',[round(np.median([q[j][2] for q in pl])) for j in range(3)],flush=True)

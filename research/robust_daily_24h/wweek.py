# Run 2: weekly-bar dip signals, fired on the last trading day of the week (entry at that day's decision time).
import numpy as np, pandas as pd, sigs, wmin_union as U, wmin_grid as G, intra
from wmin_full import st3
_raw=sigs.raw
def wraw(spec,D):
    k=spec[0]
    if not k.startswith('w_'): return _raw(spec,D)
    wk=D.index.to_period('W-FRI'); last=pd.Series(wk,index=D.index)!=pd.Series(wk,index=D.index).shift(-1)
    W=pd.DataFrame({'h':D.High.groupby(wk).max(),'l':D.Low.groupby(wk).min(),'c':D.Close.groupby(wk).last()})
    h,l,c=W.h,W.l,W.c
    if k=='w_down': x=(c<c.shift()).astype(int).rolling(spec[1]).sum()==spec[1]
    elif k=='w_ibs': x=(c-l)/(h-l)<spec[1]
    elif k=='w_rsi': x=sigs.rsi(c,spec[1])<spec[2]
    elif k=='w_low': x=c<=l.rolling(spec[1]).min().shift()
    elif k=='w_wr': n=spec[1]; hh=h.rolling(n).max(); ll=l.rolling(n).min(); x=(hh-c)/(hh-ll)*100>spec[2]
    else: raise ValueError(k)
    m=pd.Series(x.reindex(wk).values,index=D.index).fillna(False).astype(bool)
    return m&last
sigs.raw=wraw
SPECS=[('w_down',1),('w_down',2),('w_down',3),('w_ibs',0.2),('w_ibs',0.3),('w_rsi',2,10),('w_rsi',2,20),('w_low',4),('w_low',8),('w_wr',4,80),('w_wr',4,90)]
if __name__=='__main__':
    out=[]
    for sp in SPECS:
        for tp in (0.3,0.5,0.8):
            A=pd.concat([U.run([sp],p,tp,3.0) for p in G.MK]).sort_values('date'); s=st3(A)
            pl=[st3(pd.concat([U.run([sp],p,tp,3.0,placebo=700+k) for p in G.MK]).sort_values('date')) for k in range(5)]
            rnd=[np.median([q[j][2] for q in pl]) for j in range(3)]
            out.append((sp,tp,s,rnd))
            print(f'{str(sp):18s} TP{tp}:',' | '.join(f'n{x[0]} w{x[1]} {x[2]:+.0f}/yr dd{x[3]:.0f}' for x in s),'| random',rnd,flush=True)
    pd.to_pickle(out,'wweek.pkl')

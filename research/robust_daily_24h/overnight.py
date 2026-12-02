import numpy as np, pandas as pd, wmin_grid as G, intra, sigs, itertools
def run(p,spec,exitm,placebo=None):
    z,mm,day,up,atr,pc,D,o0,dec=intra.prep(p); fx,cost=G.MK[p]
    sd=pd.Series(sigs.make(spec,D,None),index=D.index) if spec else pd.Series((D.Close>D.Close.rolling(200).mean()).astype(float).values,index=D.index)
    if placebo is not None:
        u=(D.Close>D.Close.rolling(200).mean()).values; rng=np.random.default_rng(placebo); k=int(sd.sum()); a=np.zeros(len(sd)); a[rng.choice(np.where(u)[0],k,replace=False)]=1; sd=pd.Series(a,index=D.index)
    C=z['c'];O=z['o']; t=z['t']; dser=pd.DatetimeIndex(day); out=[]
    ent_idx=np.where(mm==dec)[0]
    for i in ent_idx:
        d=dser[i]
        if d not in sd.index or not sd.loc[d]: continue
        # exit: first bar of next session at local open + exitm minutes
        j=i+1
        while j<len(C) and not (dser[j]>d and mm[j]>=o0+exitm): j+=1
        if j>=len(C) or (t[j]-t[i])>4*1440: continue
        ent=C[i]+cost; ex=O[j] if exitm==0 else C[j]
        lot=1000/(C[-1]*fx); scl=C[-1]/C[i]; out.append((d,lot*fx*scl*(ex-ent)))
    return pd.DataFrame(out,columns=['date','pnl'])
if __name__=='__main__':
    for spec in [None,('ibs',0.2),('downN',3),('wr',10,80),('rsi',2,10)]:
        for exitm in (0,30):
            A=pd.concat([run(p,spec,exitm) for p in G.MK]).sort_values('date'); s=intra.st(A)
            print(spec,f'exit open+{exitm}m:',' | '.join(f'n{x[0]} w{x[1]} {x[2]:+.0f}/yr dd{x[3]:.0f}' for x in s),flush=True)

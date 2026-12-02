# Run 2: equal-risk sizing for 3-down quick across 8 indices (weight = median ATR% / market ATR% over 2012-19 design window, frozen after).
import numpy as np, pandas as pd, wmin_grid as G, wmin_union as U, intra, sigs
R={}; w={}
for p in G.MK:
    z,D=G.load(p); a=(sigs.atr(D)/D.Close)['2012':'2019'].median(); w[p]=a; R[p]=U.run([('downN',3)],p,0.3,3.0)
med=np.median(list(w.values())); W={p:med/v for p,v in w.items()}; print({p:round(v,2) for p,v in W.items()})
for name,wt in (('equal $',{p:1 for p in G.MK}),('equal risk',W)):
    A=pd.concat([R[p].assign(pnl=R[p].pnl*wt[p]) for p in G.MK]).sort_values('date')
    s=intra.st(A[['date','pnl']]); print(name,' | '.join(f'n{x[0]} w{x[1]} {x[2]:+.0f}/yr dd{x[3]:.0f}' for x in s))
for p in G.MK: print(p,' | '.join(f'{x[2]:+.0f}/yr dd{x[3]:.0f}' for x in intra.st(R[p][['date','pnl']])))

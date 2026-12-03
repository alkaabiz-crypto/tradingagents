import numpy as np, pandas as pd, wmin_grid as G, wmin_union as U, wsearch as W, intra, wtime
for tp in (0.3,0.35,0.4,0.45):
    a=W.stats(wtime.drun(tp,'none'),'1990-01-01','2012-01-01')
    M=pd.concat([U.run([('downN',3)],p,tp,3.0) for p in G.MK]).sort_values('date'); s=intra.st(M[['date','pnl']])
    pl=[intra.st(pd.concat([U.run([('downN',3)],p,tp,3.0,placebo=40+k) for p in G.MK]).sort_values('date')[['date','pnl']]) for k in range(5)]
    print(f'TP{tp}: 1990-2011 n{a[0]} w{a[1]} {a[2]:+.0f}/yr dd{a[3]:.0f} |',' | '.join(f'n{x[0]} w{x[1]} {x[2]:+.0f}/yr dd{x[3]:.0f}' for x in s),'| rnd',[round(np.median([q[j][2] for q in pl])) for j in range(3)],flush=True)

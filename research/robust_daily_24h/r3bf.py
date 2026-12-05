# Round 52b: close at/below prior 20-day low, above 200-day; buy at decision time, TP 0.3/0.5 ATR, stop 3 ATR, max 5 days; 8 indices minute CFD + random placebo. Per $1k notional.
import numpy as np, pandas as pd, wmin_grid as G, intra
def show(lab,R):
    s=intra.st(R[R.date>='2012'][['date','pnl']]); print(f'{lab:22s}',' | '.join(f'n{x[0]} w{x[1]} {x[2]:+.0f}/yr dd{x[3]:.0f}' for x in s),flush=True)
for tp in (0.3,0.5):
    tot=[];rnd=[]
    for p in G.MK:
        R=G.run((('lowN',20),None,tp,3.0,'5day','once'),p); show(f'{p} tp{tp}',R); tot.append(R)
        rnd.append(G.run((('lowN',20),None,tp,3.0,'5day','once'),p,placebo=801))
    show(f'ALL 8 tp{tp}',pd.concat(tot)); show(f'ALL 8 random tp{tp}',pd.concat(rnd))

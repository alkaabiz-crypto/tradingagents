# Round 36: (a) 3-down USTEC by year on minute CFD data, TP variants; (b) Mix A index rule (3-down, TP 0.8 ATR, stop 3, once) frozen on unseen GER40/AUS200/HK50 + random-day check. P&L per $1000 notional.
import numpy as np, pandas as pd, wmin_grid as G, intra
def yr(R): return R.groupby(R.date.dt.year).pnl.sum().round(0).to_dict()
R=G.run((('downN',3),None,0.8,3.0,'none','once'),'NSXUSD'); print('USTEC down3 by year',yr(R),flush=True)
for tp in (0.3,0.5,0.8,1.2):
    for stop in (1.5,3.0):
        R=G.run((('downN',3),None,tp,stop,'none','once'),'NSXUSD'); s=intra.st(R[R.date>='2012'][['date','pnl']])
        print(f'USTEC tp{tp} st{stop}',' | '.join(f'n{x[0]} w{x[1]} {x[2]:+.0f}/yr dd{x[3]:.0f}' for x in s),flush=True)
for p in ('GRXEUR','AUXAUD','HKXHKD'):
    for pl in (None,501,502,503):
        R=G.run((('downN',3),None,0.8,3.0,'none','once'),p,placebo=pl); s=intra.st(R[R.date>='2012'][['date','pnl']])
        print(f'{p} {"real" if pl is None else "rand"+str(pl)}',' | '.join(f'n{x[0]} w{x[1]} {x[2]:+.0f}/yr dd{x[3]:.0f}' for x in s),flush=True)

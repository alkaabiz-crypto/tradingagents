# Round 28c: same candidate (no cap) via daily replay (dcad, Yahoo official daily bars) over 2012-26, vs minute engine (histdata CFD), to see where the paper-logic gap comes from.
import numpy as np, pandas as pd
src=open('r3o.py').read().split("US=['SPXUSD'")[0]
src=src.replace("end='2012-01-01'","end='2027-01-01'"); exec(src)
SI=['SPXUSD','NSXUSD','JPXJPY']; OFF=['GRXEUR']
Dd=build(dailies,SI,OFF); M=build(mins,SI,OFF)
for lab,T in (('daily replay (Yahoo)',Dd),('minute engine (CFD)',M)):
    T=T[T.date>='2012-01-01']; s=intra.st(T[['date','pnl']]); print(f'{lab:22s}',' | '.join(f'n{x[0]} w{x[1]} {x[2]:+.0f}/yr dd{x[3]:.0f}' for x in s))
for m in G.MK:
    if m=='GRXEUR': continue
    a=Dd[(Dd.m==m)&(Dd.date>='2012-01-01')].pnl.sum(); b=M[M.m==m].pnl.sum(); print(m,f'daily {a:+.0f}  minute {b:+.0f}')

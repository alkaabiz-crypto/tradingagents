# Round 35: Mix A on the minute CFD engine (histdata DST-fixed, decision times per prep.CFG), 2012-26. TOM US500 leg from the daily paper logic. Random-day versions for the minute legs.
import numpy as np, pandas as pd, wmin_grid as G, intra
exec(open('r3am.py').read().split("for gap in (False,True):")[0])
NOT={'SPXUSD':1027,'NSXUSD':1353,'UKXGBP':730,'JPXJPY':1200,'FRXEUR':485}
LEGS=[('SPXUSD',('wr',10,80),0.8,'sigoff','wr10 US500'),('SPXUSD',('downN',3),0.3,'none','down3q US500'),('NSXUSD',('downN',3),0.8,'none','down3 USTEC'),
      ('UKXGBP',('downN',3),0.8,'none','down3 UK100'),('JPXJPY',('downN',3),0.8,'none','down3 JP225'),('FRXEUR',('downN',3),0.8,'none','down3 FR40')]
def minute(pl=None):
    out=[]
    for p,spec,tp,ex,lab in LEGS:
        R=G.run((spec,None,tp,3.0,ex,'once'),p,placebo=pl); R['pnl']=R.pnl*NOT[p]/1000; R['leg']=lab; out.append(R[['date','pnl','leg']])
    return pd.concat(out)
MA=run(True); tom=MA[MA.rule=='tom'][['date','pnl']].assign(leg='tom US500')
def rep(lab,T):
    T=T[T.date>='2012-01-01']; s=intra.st(T[['date','pnl']]); print(f'{lab:28s}',' | '.join(f'n{x[0]} w{x[1]} {x[2]:+.0f}/yr dd{x[3]:.0f}' for x in s),flush=True)
M=minute(); rep('Mix A minute (+daily TOM)',pd.concat([M,tom]))
rep('Mix A daily paper logic',MA[['date','pnl']])
for leg in M.leg.unique(): rep('  minute '+leg,M[M.leg==leg])
for k in range(3): rep(' random minute legs (+TOM)',pd.concat([minute(pl=1100+k),tom]))

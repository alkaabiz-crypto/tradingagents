# Round 61: Hazza's rule (Dec 5): backtests start in 2000. Mix A (daily paper logic, mark per trade) for 2000-2011 / 2012-2023 / 2024+, per leg too.
import numpy as np, pandas as pd
exec(open('r3ao.py').read().split("M=minute()")[0])
def st(T,a,b):
    q=T[(T.date>=a)&(T.date<b)].sort_values('date'); y=(min(pd.Timestamp(b),pd.Timestamp('2026-12-05'))-pd.Timestamp(a)).days/365; cc=q.pnl.cumsum()
    yl=(q.groupby(q.date.dt.year).pnl.sum()<0).sum()
    return f'n{len(q)} w{(q.pnl>0).mean():.2f} {q.pnl.sum()/y:+.0f}/yr dd{(cc-cc.cummax()).min():.0f} losing yrs {yl}'
S=(('2000','2012'),('2012','2024'),('2024','2027'))
print('Mix A daily  ',' | '.join(st(MA,a,b) for a,b in S))
for r in MA.rule.unique(): print('  ',r,' | '.join(st(MA[MA.rule==r],a,b) for a,b in S))
M=pd.concat([minute(),tom]); print('Mix A minute (2012+)',' | '.join(st(M,a,b) for a,b in S[1:]))
q=MA[MA.date>='2000'].sort_values('date'); cc=q.pnl.cumsum(); dd=cc-cc.cummax(); i=dd.idxmin(); print('worst drop 2000-26',round(dd.min()),'at',q.loc[i,'date'].date())

import ta_bots as T, numpy as np, pandas as pd
base={}
def show(tag):
    for nm,b in T.BOTS.items():
        R=T.run(b); p1=T.stats(R,'2012-01-01','2024-01-01'); p2=T.stats(R,'2024-01-01','2026-12-01')
        print(f'  [{tag}] {nm}: pre ${p1[1]:+.0f}/yr drop ${p1[2]:.0f} | 2024+ ${p2[1]:+.0f}/yr drop ${p2[2]:.0f}')
R=T.run(T.BOTS['IBS long DCA']); print('IBS long by ENTRY year:',R.groupby(R.t0.dt.year).spnl.sum().round(0).astype(int).to_dict())
T.SPREAD,T.SLIP=0.80,0.20; show('costs x2')
T.SPREAD,T.SLIP=1.20,0.30; show('costs x3')
T.SPREAD,T.SLIP=0.40,0.10
T.decs=T.decs+2; show('enter 2 min late')

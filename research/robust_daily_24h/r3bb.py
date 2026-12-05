# Round 48: Mix A 3-down legs UK100/JP225/FR40 at 4 decision minutes (rebuilt files) + main file for reference. Mix A min-lot notional.
import numpy as np, pandas as pd, wmin_grid as G, intra
NOT={'UKXGBP':730,'JPXJPY':1200,'FRXEUR':485}
DEC={'UKXGBP':('1615','1620','1625','1628'),'JPXJPY':('1445','1450','1455','1458'),'FRXEUR':('1715','1720','1725','1728')}
def rep(lab,T):
    s=intra.st(T[T.date>='2012'][['date','pnl']]); print(f'{lab:22s}',' | '.join(f'n{x[0]} w{x[1]} {x[2]:+.0f}/yr dd{x[3]:.0f}' for x in s),flush=True)
for p in NOT:
    G.Z.pop(p,None); R=G.run((('downN',3),None,0.8,3.0,'none','once'),p); R['pnl']=R.pnl*NOT[p]/1000; rep(f'{p} main file',R)
    for dec in DEC[p]:
        z=dict(np.load(f'/home/user/hd/dsens/m_{p}_{dec}.npz')); D=pd.DataFrame({'High':z['dH'],'Low':z['dL'],'Close':z['dC']},index=pd.to_datetime(z['dates'],unit='D')); G.Z[p]=(z,D)
        R=G.run((('downN',3),None,0.8,3.0,'none','once'),p); R['pnl']=R.pnl*NOT[p]/1000; rep(f'{p} {dec}',R)

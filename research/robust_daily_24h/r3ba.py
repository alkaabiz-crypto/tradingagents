# Round 47: Mix A US legs (wr10 US500, 3-down quick US500, 3-down USTEC) with decision time 15:45/15:50/15:55/15:58 NY. Per Mix A min-lot notional.
import numpy as np, pandas as pd, wmin_grid as G, intra
NOT={'SPXUSD':1027,'NSXUSD':1353}
LEGS=[('SPXUSD',('wr',10,80),0.8,'sigoff','wr10 US500'),('SPXUSD',('downN',3),0.3,'none','down3q US500'),('NSXUSD',('downN',3),0.8,'none','down3 USTEC')]
def rep(lab,T):
    s=intra.st(T[T.date>='2012'][['date','pnl']]); print(f'{lab:26s}',' | '.join(f'n{x[0]} w{x[1]} {x[2]:+.0f}/yr dd{x[3]:.0f}' for x in s),flush=True)
for dec in ('1545','1550','1555','1558'):
    for p in NOT:
        G.Z.pop(p,None)
        if dec!='1555':
            z=dict(np.load(f'/home/user/hd/dsens/m_{p}_{dec}.npz')); D=pd.DataFrame({'High':z['dH'],'Low':z['dL'],'Close':z['dC']},index=pd.to_datetime(z['dates'],unit='D')); G.Z[p]=(z,D)
    allp=[]
    for p,spec,tp,ex,lab in LEGS:
        R=G.run((spec,None,tp,3.0,ex,'once'),p); R['pnl']=R.pnl*NOT[p]/1000; rep(f'{dec} {lab}',R); allp.append(R)
    rep(f'{dec} US legs total',pd.concat(allp))

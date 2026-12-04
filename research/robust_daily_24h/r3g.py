# Run 3 round 6: (d) month-of-year for 3-down TP 0.4 (design 1990-2011 daily -> exclude losing months, test 2012-26 minute);
# (b) VIX backwardation (VIX > VIX3M at the prior close) split of 3-down trades, 2012-26 minute.
import numpy as np, pandas as pd, wmin_grid as G, wmin_union as U, wsearch as W, intra, wtime
d=wtime.drun(0.4,'none'); d['date']=pd.DatetimeIndex(d.date); d['t0']=d.date
mon=d[d.date<'2012'].groupby(d.date.dt.month).pnl.agg(['sum','count']); print('1990-2011 by month (exit month):'); print((mon['sum']/22).round(1).to_dict())
bad=[m for m,v in mon['sum'].items() if v<0]; print('losing months in design:',bad)
M=[]
for p in G.MK:
    z,D=G.load(p); R=U.run([('downN',3)],p,0.4,3.0); R['t0']=pd.to_datetime(z['t'][R.i0.astype(int)],unit='m'); M.append(R)
M=pd.concat(M).sort_values('date')
print('all     ',intra.st(M[['date','pnl']]))
print('no bad m',intra.st(M[~M.t0.dt.month.isin(bad)][['date','pnl']]))
vix=W.vix if isinstance(W.vix,pd.Series) else W.vix.iloc[:,0]
v3=pd.read_pickle('macro/vix3m.pkl'); back=(vix.reindex(v3.index)>v3).shift(1)   # prior day's state
M['back']=back.reindex(M.t0.dt.normalize()).values
for k,q in M.groupby('back'): print('VIX>VIX3M' if k else 'contango ',intra.st(q[['date','pnl']]), 'avg/trade',round(q.pnl.mean(),2))

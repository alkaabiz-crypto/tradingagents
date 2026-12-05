# Round 45: Mix A minute legs, 2x lot when the index's ATR% is in its calm bottom third (252-day rank, known at entry) vs 1x and plain 2x. TOM leg 1x.
import numpy as np, pandas as pd
exec(open('r3ao.py').read().split("M=minute()")[0])
out=[]
for p,spec,tp,ex,lab in LEGS:
    z,_=G.load(p); R=G.run((spec,None,tp,3.0,ex,'once'),p); R['pnl']=R.pnl*NOT[p]/1000
    dates=pd.to_datetime(z['dates'],unit='D'); ap=pd.Series(z['atr_d']/z['dC'],index=dates)
    calm=ap.rolling(252).apply(lambda x:(x[:-1]<x[-1]).mean(),raw=True)<1/3
    ed=pd.to_datetime(z['t'][R.i0.astype(int)],unit='m'); k=np.clip(dates.searchsorted(ed,side='right')-1,0,None)
    R['calm']=calm.values[k]; R['leg']=lab; out.append(R[['date','pnl','calm','leg']])
M=pd.concat(out); T=tom.assign(calm=False)
print('calm share',round(M.calm.mean(),2))
rep('1x',pd.concat([M,T])[['date','pnl']])
rep('2x when calm',pd.concat([M.assign(pnl=np.where(M.calm,2,1)*M.pnl),T])[['date','pnl']])
rep('2x always',pd.concat([M.assign(pnl=2*M.pnl),T.assign(pnl=2*T.pnl)])[['date','pnl']])
c=M[M.calm]; n=M[~M.calm]; print('per-trade calm',round(c.pnl.mean(),2),'n',len(c),'| other',round(n.pnl.mean(),2),'n',len(n))

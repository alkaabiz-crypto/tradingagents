# Round 41: Mix A (daily paper logic) + tradingagents' own T1 BTC Williams (0.01 BTC) / T2 ETH Williams (0.1 ETH), frozen daily3_paper.py rules, Binance daily.
import numpy as np, pandas as pd
exec(open('r3ao.py').read().split("M=minute()")[0])
b=pd.read_pickle('bin_daily.pkl')
def will(sym,u,cost):
    d=b[sym]; R=(d.high-d.low).shift(); U=d.open+0.5*R; D=d.open-0.5*R; up=d.high>=U; dn=d.low<=D
    c=6.4*u if cost is None else cost*d.open*u
    p=np.where(up&dn,-u*(U-D),np.where(up,u*(d.close-np.maximum(U,d.open)),np.where(dn,u*(np.minimum(D,d.open)-d.close),0)))
    p=p-np.where(up|dn,c+2e-4*u*d.open,0); return pd.DataFrame({'date':d.index,'pnl':p})[R.notna().values&(up|dn).values]
def era(lab,T):
    o=[]
    for a,z in (('2018','2024'),('2024','2027')):
        q=T[(T.date>=a)&(T.date<z)].sort_values('date'); y=(pd.Timestamp(min(z,'2026-12-01'))-pd.Timestamp(a)).days/365; c=q.pnl.cumsum()
        o.append(f'{q.pnl.sum()/y:+.0f}/yr dd{(c-c.cummax()).min():.0f}')
    print(f'{lab:28s}',' | '.join(o),flush=True)
A=MA[['date','pnl']]; t1=will('BTC',0.01,None); t2=will('ETH',0.1,7e-4)
for lab,T in (('Mix A',A),('T1 BTC Williams',t1),('T2 ETH Williams',t2),('Mix A + T1',pd.concat([A,t1])),('Mix A + T2',pd.concat([A,t2]))): era(lab,T)
m=A.groupby(A.date.dt.to_period('M')).pnl.sum()
for lab,T in (('T1',t1),('T2',t2)):
    n=T.groupby(T.date.dt.to_period('M')).pnl.sum(); j=pd.concat([m,n],axis=1).fillna(0); j=j[j.index>=pd.Period('2018-01','M')]
    print(lab,'monthly corr',round(j.corr().iloc[0,1],2),'| 2020 Feb-Apr',j[(j.index>=pd.Period('2020-02','M'))&(j.index<=pd.Period('2020-04','M'))].sum().round(0).tolist(),'| 2022',j[j.index.year==2022].sum().round(0).tolist())

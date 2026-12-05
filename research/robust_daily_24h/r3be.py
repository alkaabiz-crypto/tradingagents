# Round 51: Plan A legs on BTC with exact planA_paper.py formula (0.01 lot, $6.40/coin + 2bp, both-hit = 2 costs), Binance daily. Per year + Plan A with/without Williams.
import numpy as np, pandas as pd
b=pd.read_pickle('bin_daily.pkl'); d=b['BTC']
def brk(d,kind,q=0.01):
    o,h,l,cl=d.open,d.high,d.low,d.close; rg=h-l
    if kind=='nr4': U,D=h.shift(),l.shift(); ok=(rg<=rg.rolling(4).min()).shift().fillna(False)
    else: U,D=o+0.5*rg.shift(),o-0.5*rg.shift(); ok=pd.Series(True,index=d.index)
    up,dn=(h>=U)&ok,(l<=D)&ok; eL,eS=np.maximum(U,o),np.minimum(D,o)
    p=np.where(up&dn,-(U-D)*q,np.where(up,(cl-eL)*q,np.where(dn,(eS-cl)*q,0.0)))
    return pd.Series(p,index=d.index).fillna(0)-((up|dn)*1+(up&dn)*1)*(6.4*q+2e-4*cl*q)
e=b['ETH']; s=(e.close>e.close.rolling(50).mean()).astype(float).shift().fillna(0); eth=(s*e.close.diff().fillna(0)*0.1-(s.diff().abs()>0)*5e-4/2*e.close*0.1)
W=brk(d,'w'); N=brk(d,'nr4')
print('Williams by year',W.groupby(W.index.year).sum().round(0).to_dict())
print('NR4 by year',N.groupby(N.index.year).sum().round(0).to_dict())
r12=W.rolling(365).sum(); print('Williams rolling-12m: share of days >0 since 2019',round((r12[r12.index>='2019']>0).mean(),2),'| since 2024',round((r12[r12.index>='2024']>0).mean(),2),'| last',round(r12.iloc[-1],0))
def st(lab,x):
    o=[]
    for a,z in (('2018','2024'),('2024','2027')):
        q=x[(x.index>=a)&(x.index<z)]; y=(q.index.max()-q.index.min()).days/365; c=q.cumsum(); o.append(f'{q.sum()/y:+.0f}/yr dd{(c-c.cummax()).min():.0f}')
    print(f'{lab:28s}',' | '.join(o))
cr=pd.concat([W,N,eth],axis=1).fillna(0)
st('crypto legs with Williams',cr.sum(axis=1)); st('crypto legs without Williams',cr.iloc[:,1:].sum(axis=1)); st('Williams alone',W)

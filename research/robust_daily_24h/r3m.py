import numpy as np, pandas as pd, sys
sys.argv=['x']; import importlib
src=open('r3l.py').read().split("report('candidate'")[0]; exec(src)
ORDER={'AUXAUD':0,'JPXJPY':1,'HKXHKD':2,'UKXGBP':3,'GRXEUR':4,'FRXEUR':5,'SPXUSD':6,'NSXUSD':7}
def combo2(f,pl=None,mode='first2',k=0.0):
    A=f(0.3,pl); B=f(0.8,pl)
    key=pd.concat([A[['day','m','sev']],B[['day','m','sev']]]).drop_duplicates(['day','m']).reset_index(drop=True)
    if mode=='first2':
        key['o']=key.m.map(ORDER); key['rk']=key.sort_values('o').groupby('day').cumcount()+1; ok=key[key.rk<=2]
    elif mode=='thr': ok=key[key.sev>=k]
    elif mode=='lookahead': key['rk']=key.groupby('day').sev.rank(ascending=False,method='first'); ok=key[key.rk<=2]
    ok=set(map(tuple,ok[['day','m']].values))
    sel=lambda T: T[[ (d,m) in ok for d,m in zip(T.day,T.m)]].assign(pnl=lambda x:x.pnl*0.5)
    return pd.concat([sel(A),sel(B)]).sort_values('date')
for name,kw in (('causal first2',dict(mode='first2')),('drop>=2.0 ATR',dict(mode='thr',k=2.0)),('drop>=2.5 ATR',dict(mode='thr',k=2.5)),('drop>=3.0 ATR',dict(mode='thr',k=3.0))):
    report(name,combo2(mins,**kw),combo2(dailies,**kw))
    if name in ('causal first2','drop>=2.5 ATR'):
        for j in range(3): report('  random',combo2(mins,pl=200+j,**kw),combo2(dailies,pl=200+j,**kw))

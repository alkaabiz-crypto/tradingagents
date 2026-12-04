# Round 15: oil brain (tradingagents/analytics/oil.py) as regime filter on USO 3-down quick (TP 0.3/0.8, stop 3, $1k, 0.03% cost). Features lagged 1 day (Yahoo futures date caution).
import sys; sys.path.insert(0,'/home/user/tradingagents')
import numpy as np, pandas as pd, os, time, wetf, wsearch as W, sigs
from tradingagents.analytics.oil import oil_features
SY={'wti':'CL=F','brent':'BZ=F','rbob':'RB=F','ho':'HO=F','ovx':'^OVX','usdcad':'CAD=X','xle':'XLE'}
if os.path.exists('oilbrain.pkl'): F=pd.read_pickle('oilbrain.pkl')
else:
    F={}
    for k,s in SY.items(): F[k]=wetf.y(s).rename(columns=str.title); time.sleep(0.5)
    pd.to_pickle(F,'oilbrain.pkl')
E=pd.read_pickle('cmd_etf.pkl'); X=E['USO']; F['uso']=X.rename(columns=str.title)
f=oil_features(F).shift(1).reindex(X.index).ffill(limit=3)
D=X.rename(columns=str.title); base=sigs.make(('downN',3),D,None).astype(bool)
C={'all':np.ones(len(X),bool),'backwardation':(f.carry_60d>0.02).values,'contango':(f.carry_60d<-0.02).values,
   'ovx high':(f.ovx_pct_rank>0.7).values,'ovx low':(f.ovx_pct_rank<0.3).values,'crack rich':(f.crack_321_z252>0.5).values,'crack poor':(f.crack_321_z252<-0.5).values,
   'wti>sma200':(f.wti_vs_sma200>0).values,'brent-wti wide':(f.brent_wti_z60>1).values,'xle beats wti':(f.xle_minus_wti_20d>0).values}
def tr(sig,tp):
    px=X.close.iloc[-1]; lot=1000/px; cost=0.0003*px
    b=dict(sig='pre',sigarr=sig.astype(float),dirm='long',win='once',step=1.0,stepm=1.0,ne=0,lots=[lot],tp=tp,stop=3.0,exit='none',addm=1,spread=cost*0.75,slip=cost*0.25)
    r,R=W.dcad.replay(X,b,W.vix,start='2007-01-01',end='2027-01-01',path='high_first'); R['date']=pd.DatetimeIndex(R.date); return R
for name,m in C.items():
    s=base&m; R=pd.concat([tr(s,0.3).assign(pnl=lambda x:x.pnl/2),tr(s,0.8).assign(pnl=lambda x:x.pnl/2)])
    out=[]
    for a,b,yrs in (('2007','2016',9),('2016','2024',8),('2024','2027',2.9)):
        q=R[(R.date>=a)&(R.date<b)].sort_values('date'); eq=q.pnl.cumsum(); dd=(eq-eq.cummax()).min() if len(q) else 0
        out.append(f'n{len(q)} w{(q.pnl>0).mean():.2f} {q.pnl.sum()/yrs:+.0f}/yr dd{dd:.0f}')
    print(f'{name:15s}',' | '.join(out),flush=True)
# random check for 'brent-wti wide': random 40% subsets of base signals
m=C['brent-wti wide']; frac=(base&m).sum()/base.sum(); rng=np.random.default_rng(3); ok=0; N=40
for k in range(N):
    s=base&(rng.random(len(X))<frac); R=pd.concat([tr(s,0.3).assign(pnl=lambda x:x.pnl/2),tr(s,0.8).assign(pnl=lambda x:x.pnl/2)])
    v=[R[(R.date>=a)&(R.date<b)].pnl.sum()/y for a,b,y in (('2007','2016',9),('2016','2024',8),('2024','2027',2.9))]
    ok+= all(x>0 for x in v) and v[0]>=16 and v[1]>=12
print('random subsets matching brent-wti wide in all eras:',ok,'of',N)

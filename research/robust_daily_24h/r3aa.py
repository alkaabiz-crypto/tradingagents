# Round 22: GLD/SLV 3-down quick split scaled to Exness min lot (XAU 1 oz ~ $4,000 notional; XAG 0.01 lot = 50 oz ~ $2,500). Daily replay 2005-26 (GLD), 2006-26 (SLV), cost 0.01%/0.03%.
import numpy as np, pandas as pd, wsearch as W, sigs
E=pd.read_pickle('cmd_etf.pkl')
def tr(X,tp,notional,cost,pl=None):
    D=X.rename(columns=str.title); s=sigs.make(('downN',3),D,None)
    if pl is not None:
        up=(D.Close>D.Close.rolling(200).mean()).values; rng=np.random.default_rng(pl); k=int(s.sum()); s=np.zeros(len(s)); s[rng.choice(np.where(up)[0],k,replace=False)]=1
    px=X.close.iloc[-1]; lot=notional/px; c=cost*px
    b=dict(sig='pre',sigarr=s,dirm='long',win='once',step=1.0,stepm=1.0,ne=0,lots=[lot],tp=tp,stop=3.0,exit='none',addm=1,spread=c*0.75,slip=c*0.25)
    r,R=W.dcad.replay(X,b,W.vix,start='2005-01-01',end='2027-01-01',path='high_first'); R['date']=pd.DatetimeIndex(R.date); return R
for s,notl,cost in (('GLD',4000,0.0001),('SLV',2500,0.0003)):
    X=E[s]
    for pl in (None,1,2,3):
        R=pd.concat([tr(X,0.3,notl,cost,pl).assign(pnl=lambda x:x.pnl/2),tr(X,0.8,notl,cost,pl).assign(pnl=lambda x:x.pnl/2)]).sort_values('date')
        o=[]
        for a,b,y in (('2005','2012',7),('2012','2024',12),('2024','2027',2.9)):
            q=R[(R.date>=a)&(R.date<b)]; eq=q.pnl.cumsum(); dd=(eq-eq.cummax()).min() if len(q) else 0
            o.append(f'n{len(q)} w{(q.pnl>0).mean():.2f} {q.pnl.sum()/y:+.0f}/yr dd{dd:.0f}')
        print(s,'real' if pl is None else f'rand{pl}',' | '.join(o),flush=True)

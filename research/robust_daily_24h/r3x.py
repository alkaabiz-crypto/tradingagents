# Round 19: limit entry below the 3-down close. Implemented as a near-zero first order at the close plus a full-size add at close - step ATR (eng2 basket, TP/stop from average).
# The limit stays live until price first reaches close + TP (then nothing is bought), so it is "good until the bounce", not strictly next session only.
import numpy as np, pandas as pd
exec(open('r3w.py').read().split("report('no add'")[0])
def runA2(p,tp,stop,ne,step,pl=None):
    z,D=G.load(p); fx,cost=G.MK[p]; sd=sigs.make(('downN',3),D,None)
    if pl is not None:
        up=(D.Close>D.Close.rolling(200).mean()).values; rng=np.random.default_rng(pl); k=int(sd.sum()); sd=np.zeros(len(sd)); sd[rng.choice(np.where(up)[0],k,replace=False)]=1
    di=z['di']; ok=di>=0; dic=np.clip(di,0,None); s=np.where(ok,sd[dic],0).astype(float); allow=ok&(z['since']<5); zz=np.zeros(len(s),np.bool_); ao=np.ones(len(s),np.bool_)
    lot=1000/(z['c'][-1]*fx); scl=z['c'][-1]/z['c']; rec=np.zeros((20000,4)); L=np.zeros(12); L[0]=lot*0.001; L[1]=lot
    r=U.run2(z['o'],z['h'],z['l'],z['c'],s,allow,ao,zz,zz,z['atr'],0,len(s),step,1.0,L,1,tp,stop,0,fx,cost*0.75*0.001,cost*0.25*0.001,100000.0,rec,scl,1,0.0,0.0,0.0,zz,zz)
    R=pd.DataFrame(rec[:r[6]],columns=['i0','i1','pnl','k']); R['date']=pd.to_datetime(z['t'][R.i1.astype(int)],unit='m'); R['m']=p; return R
def runD2(p,tp,stop,ne,step,pl=None):
    m=MD[p]; X=W.d[m]; D=X.rename(columns=str.title); s=sigs.make(('downN',3),D,None)
    if pl is not None:
        up=(D.Close>D.Close.rolling(200).mean()).values; rng=np.random.default_rng(pl); k=int(s.sum()); s=np.zeros(len(s)); s[rng.choice(np.where(up)[0],k,replace=False)]=1
    px=X.close.iloc[-1]; lot=1000/px; cost=P.CP[m]/100*px
    b=dict(sig='pre',sigarr=s,dirm='long',win='once',step=step,stepm=1.0,ne=1,lots=[lot*0.001,lot],tp=tp,stop=stop,exit='none',addm=1,spread=cost*0.75,slip=cost*0.25)
    r,R=W.dcad.replay(X,b,W.vix,start=P.ST.get(m,'1990-01-02'),end='2012-01-01',path='high_first'); R['date']=pd.DatetimeIndex(R.date); R['m']=p; return R
def real(T): return T[T.pnl.abs()>0.05]   # drop the tiny-only trades (limit never filled)
for st in (0.3,0.5):
    report(f'limit -{st}',real(cand(runA2,1,st)),real(cand(runD2,1,st)))
for k in range(2): report(' random -0.5',real(cand(runA2,1,0.5,pl=600+k)),real(cand(runD2,1,0.5,pl=600+k)))

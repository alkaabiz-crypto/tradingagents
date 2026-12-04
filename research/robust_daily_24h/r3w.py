# Round 18: candidate with ONE add (same size) at -step ATR, TP/stop from average (eng2 basket); real min lots. Random check.
import numpy as np, pandas as pd
src=open('r3o.py').read().split("US=['SPXUSD'")[0]; exec(src)
import wmin_union as U
def runA(p,tp,stop,ne,step,pl=None):
    z,D=G.load(p); fx,cost=G.MK[p]; sd=sigs.make(('downN',3),D,None)
    if pl is not None:
        up=(D.Close>D.Close.rolling(200).mean()).values; rng=np.random.default_rng(pl); k=int(sd.sum()); sd=np.zeros(len(sd)); sd[rng.choice(np.where(up)[0],k,replace=False)]=1
    di=z['di']; ok=di>=0; dic=np.clip(di,0,None); s=np.where(ok,sd[dic],0).astype(float); allow=ok&(z['since']<5); zz=np.zeros(len(s),np.bool_); ao=np.ones(len(s),np.bool_)
    lot=1000/(z['c'][-1]*fx); scl=z['c'][-1]/z['c']; rec=np.zeros((20000,4)); L=np.zeros(12); L[0]=lot; L[1]=lot
    r=U.run2(z['o'],z['h'],z['l'],z['c'],s,allow,z['trend'] if ne==0 else ao,zz,zz,z['atr'],0,len(s),step,1.0,L,ne,tp,stop,0,fx,cost*0.75,cost*0.25,100000.0,rec,scl,1,0.0,0.0,0.0,zz,zz)
    R=pd.DataFrame(rec[:r[6]],columns=['i0','i1','pnl','k']); R['date']=pd.to_datetime(z['t'][R.i1.astype(int)],unit='m'); R['m']=p; return R
def runD(p,tp,stop,ne,step,pl=None):
    m=MD[p]; X=W.d[m]; D=X.rename(columns=str.title); s=sigs.make(('downN',3),D,None)
    if pl is not None:
        up=(D.Close>D.Close.rolling(200).mean()).values; rng=np.random.default_rng(pl); k=int(s.sum()); s=np.zeros(len(s)); s[rng.choice(np.where(up)[0],k,replace=False)]=1
    px=X.close.iloc[-1]; lot=1000/px; cost=P.CP[m]/100*px
    b=dict(sig='pre',sigarr=s,dirm='long',win='once',step=step,stepm=1.0,ne=ne,lots=[lot,lot],tp=tp,stop=stop,exit='none',addm=1,spread=cost*0.75,slip=cost*0.25)
    r,R=W.dcad.replay(X,b,W.vix,start=P.ST.get(m,'1990-01-02'),end='2012-01-01',path='high_first'); R['date']=pd.DatetimeIndex(R.date); R['m']=p; return R
SI=['SPXUSD','NSXUSD','JPXJPY']
def cand(f,ne,step,pl=None):
    parts=[]
    for p in G.MK:
        if p=='GRXEUR': continue
        if p in SI: parts.append(f(p,0.4,3.0,ne,step,pl).assign(pnl=lambda x:x.pnl*ML[p]/1000))
        else: parts+=[f(p,0.3,3.0,ne,step,pl).assign(pnl=lambda x:x.pnl*0.5),f(p,0.8,3.0,ne,step,pl).assign(pnl=lambda x:x.pnl*0.5)]
    return pd.concat(parts).sort_values('date')
report('no add',cand(runA,0,1.0),cand(runD,0,1.0))
for st in (1.0,1.5):
    report(f'1 add @-{st}',cand(runA,1,st),cand(runD,1,st))
for k in range(2): report(' random 1@-1.0',cand(runA,1,1.0,pl=500+k),cand(runD,1,1.0,pl=500+k))

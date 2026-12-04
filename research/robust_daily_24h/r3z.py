# Round 21: mirror short: 3 up closes while below 200-day -> short at close, split TP 0.3/0.8, stop 3 ATR. Real min lots (US500/USTEC/JP225 single TP0.4, GER40 off). Then combined with long candidate.
import numpy as np, pandas as pd
exec(open('r3w.py').read().split("report('no add'")[0])
def ssig(D,pl=None):
    c=D.Close; dn=(c<c.rolling(200).mean()); x=((c>c.shift()).astype(int).rolling(3).sum()==3)&dn
    s=x.values.astype(float)
    if pl is not None:
        rng=np.random.default_rng(pl); k=int(s.sum()); s=np.zeros(len(s)); s[rng.choice(np.where(dn.values)[0],k,replace=False)]=1
    return -s
def runS(p,tp,stop,ne,step,pl=None):
    z,D=G.load(p); fx,cost=G.MK[p]; sd=ssig(D,pl)
    di=z['di']; ok=di>=0; dic=np.clip(di,0,None); s=np.where(ok,sd[dic],0).astype(float); allow=ok&(z['since']<5); zz=np.zeros(len(s),np.bool_)
    lot=1000/(z['c'][-1]*fx); scl=z['c'][-1]/z['c']; rec=np.zeros((20000,4)); L=np.zeros(12); L[0]=lot
    r=U.run2(z['o'],z['h'],z['l'],z['c'],s,allow,zz,zz,zz,z['atr'],0,len(s),1.0,1.0,L,0,tp,stop,0,fx,cost*0.75,cost*0.25,100000.0,rec,scl,1,0.0,0.0,0.0,zz,zz)
    R=pd.DataFrame(rec[:r[6]],columns=['i0','i1','pnl','k']); R['date']=pd.to_datetime(z['t'][R.i1.astype(int)],unit='m'); R['m']=p; return R
def runSD(p,tp,stop,ne,step,pl=None):
    m=MD[p]; X=W.d[m]; D=X.rename(columns=str.title); s=ssig(D,pl)
    px=X.close.iloc[-1]; lot=1000/px; cost=P.CP[m]/100*px
    b=dict(sig='pre',sigarr=s,dirm='both',win='once',step=1.0,stepm=1.0,ne=0,lots=[lot],tp=tp,stop=stop,exit='none',addm=1,spread=cost*0.75,slip=cost*0.25)
    r,R=W.dcad.replay(X,b,W.vix,start=P.ST.get(m,'1990-01-02'),end='2012-01-01',path='high_first'); R['date']=pd.DatetimeIndex(R.date); R['m']=p; return R
SM=cand(runS,0,1.0); SD=cand(runSD,0,1.0)
report('short only',SM,SD)
for k in range(3): report(' random short',cand(runS,0,1.0,pl=700+k),cand(runSD,0,1.0,pl=700+k))
LM=cand(runA,0,1.0); LD=cand(runD,0,1.0)
report('long candidate',LM,LD); report('long+short',pd.concat([LM,SM]).sort_values('date'),pd.concat([LD,SD]).sort_values('date'))

# Round 23: relative-value dip. Index's 3-day move (in ATR) is >= TH ATR worse than its peers' average; above 200-day; long, candidate exits/sizes.
# Causal: peers that close earlier the same day (AUS, JP, HK, UK, GER, FR, US500, USTEC order) use same-day values; later-closing peers use their previous-day value.
import numpy as np, pandas as pd
exec(open('r3w.py').read().split("report('no add'")[0])
ORD=['AUXAUD','JPXJPY','HKXHKD','UKXGBP','GRXEUR','FRXEUR','SPXUSD','NSXUSD']
V={}
for p,m in MD.items():
    X=W.d[m].rename(columns=str.title); X.index=pd.DatetimeIndex(X.index).normalize(); V[p]=((X.Close-X.Close.shift(3))/sigs.atr(X))
F=pd.DataFrame(V).sort_index().ffill(limit=3); Fp=F.shift(1)
REL={}
for i,p in enumerate(ORD):
    peers=[F[q] if j<i else Fp[q] for j,q in enumerate(ORD) if q!=p]
    REL[p]=F[p]-pd.concat(peers,axis=1).mean(axis=1)
TH=1.5
def rsig(p,D,pl=None):
    c=D.Close; up=(c>c.rolling(200).mean()); r=REL[p].reindex(pd.DatetimeIndex(D.index).normalize()).values
    s=((r<=-TH)&up.values).astype(float)
    if pl is not None:
        rng=np.random.default_rng(pl); k=int(s.sum()); s=np.zeros(len(s)); s[rng.choice(np.where(up.values)[0],k,replace=False)]=1
    return s
def runR(p,tp,stop,ne,step,pl=None):
    z,D=G.load(p); fx,cost=G.MK[p]; sd=rsig(p,D,pl)
    di=z['di']; ok=di>=0; dic=np.clip(di,0,None); s=np.where(ok,sd[dic],0).astype(float); allow=ok&(z['since']<5); zz=np.zeros(len(s),np.bool_)
    lot=1000/(z['c'][-1]*fx); scl=z['c'][-1]/z['c']; rec=np.zeros((20000,4)); L=np.zeros(12); L[0]=lot
    r=U.run2(z['o'],z['h'],z['l'],z['c'],s,allow,zz,zz,zz,z['atr'],0,len(s),1.0,1.0,L,0,tp,stop,0,fx,cost*0.75,cost*0.25,100000.0,rec,scl,1,0.0,0.0,0.0,zz,zz)
    R=pd.DataFrame(rec[:r[6]],columns=['i0','i1','pnl','k']); R['date']=pd.to_datetime(z['t'][R.i1.astype(int)],unit='m'); R['m']=p; R['day']=D.index.values[z['di'][R.i0.astype(int)]]; return R
def runRD(p,tp,stop,ne,step,pl=None):
    m=MD[p]; X=W.d[m]; D=X.rename(columns=str.title); s=rsig(p,D,pl)
    px=X.close.iloc[-1]; lot=1000/px; cost=P.CP[m]/100*px
    b=dict(sig='pre',sigarr=s,dirm='long',win='once',step=1.0,stepm=1.0,ne=0,lots=[lot],tp=tp,stop=stop,exit='none',addm=1,spread=cost*0.75,slip=cost*0.25)
    r,R=W.dcad.replay(X,b,W.vix,start=P.ST.get(m,'1990-01-02'),end='2012-01-01',path='high_first'); R['date']=pd.DatetimeIndex(R.date); R['m']=p; R['day']=X.index.values[(R.i0.astype(int)//4).values]; return R
for TH in (1.0,1.5,2.0):
    report(f'rel <=-{TH}',cand(runR,0,1.0),cand(runRD,0,1.0))
TH=1.5
for k in range(3): report(' random',cand(runR,0,1.0,pl=800+k),cand(runRD,0,1.0,pl=800+k))

# Round 25: eng2 trade management on the real min-lot candidate (minute 2012-26): trail after TP touch (tptra), trailing stop (trla).
import numpy as np, pandas as pd
exec(open('r3w.py').read().split("report('no add'")[0])
TRL=0.0; TPT=0.0
def runT(p,tp,stop,ne,step,pl=None):
    z,D=G.load(p); fx,cost=G.MK[p]; sd=sigs.make(('downN',3),D,None)
    if pl is not None:
        up=(D.Close>D.Close.rolling(200).mean()).values; rng=np.random.default_rng(pl); k=int(sd.sum()); sd=np.zeros(len(sd)); sd[rng.choice(np.where(up)[0],k,replace=False)]=1
    di=z['di']; ok=di>=0; dic=np.clip(di,0,None); s=np.where(ok,sd[dic],0).astype(float); allow=ok&(z['since']<5); zz=np.zeros(len(s),np.bool_)
    lot=1000/(z['c'][-1]*fx); scl=z['c'][-1]/z['c']; rec=np.zeros((20000,4)); L=np.zeros(12); L[0]=lot
    r=U.run2(z['o'],z['h'],z['l'],z['c'],s,allow,zz,zz,zz,z['atr'],0,len(s),1.0,1.0,L,0,tp,stop,0,fx,cost*0.75,cost*0.25,100000.0,rec,scl,1,0.0,TRL,TPT,zz,zz)
    R=pd.DataFrame(rec[:r[6]],columns=['i0','i1','pnl','k']); R['date']=pd.to_datetime(z['t'][R.i1.astype(int)],unit='m'); R['m']=p; return R
def rep(name,T):
    s=intra.st(T[['date','pnl']]); print(f'{name:18s}',' | '.join(f'n{x[0]} w{x[1]} {x[2]:+.0f}/yr dd{x[3]:.0f}' for x in s),flush=True)
rep('base',cand(runT,0,1.0))
for TPT in (0.1,0.2):
    rep(f'trail after TP {TPT}',cand(runT,0,1.0))
TPT=0.0
for TRL in (1.0,1.5,2.0):
    rep(f'trail stop {TRL}',cand(runT,0,1.0))
TRL=0.0
for TPT in (0.15,0.3,0.4):
    rep(f'trail after TP {TPT}',cand(runT,0,1.0))

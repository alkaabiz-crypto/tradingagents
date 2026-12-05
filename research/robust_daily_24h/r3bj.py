# Round 60: bear-regime dips (index BELOW its 200-day): tighter TP 0.2/0.3 ATR, holds 1/2/5 days, stop 1.5/3 ATR. US500/USTEC minute CFD 2012-26 + random below-200 days.
import numpy as np, pandas as pd, sigs, wmin_grid as G, intra, sys
sys.path.insert(0,'/home/user/hd/new'); from eng2 import run2
def mk(spec,D):
    c=D.Close; dn=c<c.rolling(200).mean(); return (sigs.raw(spec,D).fillna(False)&dn).values.astype(float), dn.values
def run(spec,tp,stop,days,p,pl=None):
    z,D=G.load(p); fx,cost=G.MK[p]; sd,dn=mk(spec,D)
    if pl is not None: rng=np.random.default_rng(pl); k=int(sd.sum()); sd=np.zeros(len(sd)); sd[rng.choice(np.where(dn)[0],k,replace=False)]=1
    di=z['di']; ok=di>=0; dic=np.clip(di,0,None); since=z['since']
    s=np.where(ok,sd[dic],0).astype(float); allow=ok&(since<5); zz=np.zeros(len(s),np.bool_)
    lot=1000/(z['c'][-1]*fx); scl=z['c'][-1]/z['c']; rec=np.zeros((20000,4)); L=np.zeros(12); L[0]=lot
    r=run2(z['o'],z['h'],z['l'],z['c'],s,allow,z['trend'],zz,zz,z['atr'],0,len(s),1.0,1.0,L,0,tp,stop,days*1440,fx,cost*0.75,cost*0.25,100000.0,rec,scl,1,0.0,0.0,0.0,zz,zz)
    R=pd.DataFrame(rec[:r[6]],columns=['i0','i1','pnl','k']); R['date']=pd.to_datetime(z['t'][R.i1.astype(int)],unit='m'); return R
def f(R):
    s=intra.st(R[R.date>='2012'][['date','pnl']]); return ' | '.join(f'n{x[0]} w{x[1]} {x[2]:+.0f} dd{x[3]:.0f}' for x in s)
for p in ('SPXUSD','NSXUSD'):
    for spec in (('downN',3),('downN',2),('ibs',0.1),('wr',10,80)):
        for tp in (0.2,0.3):
            for stop,days in ((1.5,1),(3,2),(3,5)):
                R=run(spec,tp,stop,days,p); rr=[run(spec,tp,stop,days,p,pl=1300+k).pnl.sum() for k in range(3)]
                print(f'{p} {spec} tp{tp} st{stop} {days}d | {f(R)} | total {R.pnl.sum():+.0f} vs rand {np.round(rr,0).tolist()}',flush=True)

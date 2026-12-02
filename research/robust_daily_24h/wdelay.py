# Run 2: entry-delay sensitivity of 3-down quick (TP 0.3, stop 3) on 8 indices: enter k minutes after the decision time.
import numpy as np, pandas as pd, sys, sigs, wmin_grid as G, intra
sys.path.insert(0,'/home/user/hd/new'); from eng2 import run2
def mrun(p,k,tp=0.3):
    z,D=G.load(p); fx,cost=G.MK[p]; sd=sigs.make(('downN',3),D,None)
    di=z['di']; ok=di>=0; dic=np.clip(di,0,None); s=np.where(ok,sd[dic],0).astype(float); allow=ok&(z['since']>=k)&(z['since']<k+5); zz=np.zeros(len(s),np.bool_)
    lot=1000/(z['c'][-1]*fx); scl=z['c'][-1]/z['c']; rec=np.zeros((20000,4)); L=np.zeros(12); L[0]=lot
    r=run2(z['o'],z['h'],z['l'],z['c'],s,allow,z['trend'],zz,zz,z['atr'],0,len(s),1.0,1.0,L,0,tp,3.0,0,fx,cost*0.75,cost*0.25,100000.0,rec,scl,1,0.0,0.0,0.0,zz,zz)
    R=pd.DataFrame(rec[:r[6]],columns=['i0','i1','pnl','k']); R['date']=pd.to_datetime(z['t'][R.i1.astype(int)],unit='m'); return R
for k in (0,5,15,30,60):
    A=pd.concat([mrun(p,k) for p in G.MK]).sort_values('date'); s=intra.st(A[['date','pnl']])
    print(f'delay {k}m:',' | '.join(f'n{x[0]} w{x[1]} {x[2]:+.0f}/yr dd{x[3]:.0f}' for x in s),flush=True)

import numpy as np, pandas as pd, wmin_grid as G, sigs, sys
from wmin_full import st3
sys.path.insert(0,'/home/user/hd/new'); from eng2 import run2
def run(p,n,ma,tp,stop=3.0):
    z,D=G.load(p); fx,cost=G.MK[p]; c=D.Close; dn=(c<c.shift()).astype(int).rolling(n).sum()==n
    sd=(dn&((c>c.rolling(ma).mean()) if ma else True)).values.astype(float)
    di=z['di']; ok=di>=0; dic=np.clip(di,0,None); s=np.where(ok,sd[dic],0).astype(float); allow=ok&(z['since']<5); zz=np.zeros(len(s),np.bool_)
    lot=1000/(z['c'][-1]*fx); scl=z['c'][-1]/z['c']; rec=np.zeros((20000,4)); L=np.zeros(12); L[0]=lot
    r=run2(z['o'],z['h'],z['l'],z['c'],s,allow,z['trend'],zz,zz,z['atr'],0,len(s),1.0,1.0,L,0,tp,stop,0,fx,cost*0.75,cost*0.25,100000.0,rec,scl,1,0.0,0.0,0.0,zz,zz)
    R=pd.DataFrame(rec[:r[6]],columns=['i0','i1','pnl','k']); R['date']=pd.to_datetime(z['t'][R.i1.astype(int)],unit='m'); return R
for n in (2,3,4):
    for ma in (0,50,100,200):
        for tp in (0.3,0.8):
            A=pd.concat([run(p,n,ma,tp) for p in G.MK]).sort_values('date'); s=st3(A)
            print(f'{n}-down trend MA{ma or "none"} TP{tp}:',' | '.join(f'n{x[0]} w{x[1]} {x[2]:+.0f}/yr dd{x[3]:.0f}' for x in s),flush=True)

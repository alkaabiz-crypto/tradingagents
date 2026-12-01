import numpy as np, pandas as pd, wmin_grid as G, wsearch as W, sigs, sys
sys.path.insert(0,'/home/user/hd/new'); from eng2 import run2
def run(spec,p,tp,stop,ne,step,lots):
    z,D=G.load(p); fx,cost=G.MK[p]; sd=sigs.make(spec,D,None)
    di=z['di']; ok=di>=0; dic=np.clip(di,0,None); since=z['since']
    s=np.where(ok,sd[dic],0).astype(float); allow=ok&(since<5); zz=np.zeros(len(s),np.bool_)
    lot=1000/(z['c'][-1]*fx); scl=z['c'][-1]/z['c']; rec=np.zeros((20000,4)); L=np.zeros(12); L[:len(lots)]=np.array(lots)*lot
    r=run2(z['o'],z['h'],z['l'],z['c'],s,allow,z['trend'],zz,zz,z['atr'],0,len(s),step,1.0,L,ne,tp,stop,0,fx,cost*0.75,cost*0.25,100000.0,rec,scl,1,0.0,0.0,0.0,zz,zz)
    R=pd.DataFrame(rec[:r[6]],columns=['i0','i1','pnl','k']); R['date']=pd.to_datetime(z['t'][R.i1.astype(int)],unit='m'); return R,r[1]
from wmin_full import st3
for spec in [('downN',3),('rsi',4,25)]:
  for tp,stop,ne,step,lots in [(0.8,3.0,0,1.0,[1]),(0.5,3.0,0,1.0,[1]),(0.5,3.0,1,1.0,[1,1]),(0.5,3.0,1,1.5,[1,1]),(0.3,3.0,1,1.0,[1,1]),(0.5,4.0,2,1.0,[1,1,1]),(0.3,3.0,0,1.0,[1])]:
    A=[];fl=0
    for p in G.MK: R,f=run(spec,p,tp,stop,ne,step,lots); A.append(R); fl=max(fl,f)
    A=pd.concat(A).sort_values('date'); s=st3(A)
    print(spec,f'tp{tp} stop{stop} adds{ne} step{step}:',' | '.join(f'n{x[0]} w{x[1]} {x[2]:+.0f}/yr dd{x[3]:.0f}' for x in s),'| worst single-market float dd',round(fl),flush=True)

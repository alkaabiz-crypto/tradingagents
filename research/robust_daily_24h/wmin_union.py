import numpy as np, pandas as pd, wmin_grid as G, sigs, sys, itertools
from wmin_full import st3
sys.path.insert(0,'/home/user/hd/new'); from eng2 import run2
def run(specs,p,tp,stop,placebo=None):
    z,D=G.load(p); fx,cost=G.MK[p]; sd=np.zeros(len(D))
    for s in specs: sd=np.maximum(sd,sigs.make(s,D,None))
    if placebo is not None:
        up=(D.Close>D.Close.rolling(200).mean()).values; rng=np.random.default_rng(placebo); k=int(sd.sum()); sd=np.zeros(len(sd)); sd[rng.choice(np.where(up)[0],k,replace=False)]=1
    di=z['di']; ok=di>=0; dic=np.clip(di,0,None); s=np.where(ok,sd[dic],0).astype(float); allow=ok&(z['since']<5); zz=np.zeros(len(s),np.bool_)
    lot=1000/(z['c'][-1]*fx); scl=z['c'][-1]/z['c']; rec=np.zeros((20000,4)); L=np.zeros(12); L[0]=lot
    r=run2(z['o'],z['h'],z['l'],z['c'],s,allow,z['trend'],zz,zz,z['atr'],0,len(s),1.0,1.0,L,0,tp,stop,0,fx,cost*0.75,cost*0.25,100000.0,rec,scl,1,0.0,0.0,0.0,zz,zz)
    R=pd.DataFrame(rec[:r[6]],columns=['i0','i1','pnl','k']); R['date']=pd.to_datetime(z['t'][R.i1.astype(int)],unit='m'); return R
SETS={'3down':[('downN',3)],'3down|rsi4':[('downN',3),('rsi',4,25)],'3down|rsi4|wr10':[('downN',3),('rsi',4,25),('wr',10,80)],
      '3down|rsi4|wr10|ibs2d':[('downN',3),('rsi',4,25),('wr',10,80),('ibs2d',0.3)],'rsi2<10|3down':[('rsi',2,10),('downN',3)]}
if __name__=='__main__':
    for name,specs in SETS.items():
        for tp in (0.3,0.5):
            A=pd.concat([run(specs,p,tp,3.0) for p in G.MK]).sort_values('date'); s=st3(A)
            pl=[st3(pd.concat([run(specs,p,tp,3.0,placebo=500+k) for p in G.MK]).sort_values('date')) for k in range(5)]
            print(f'{name:22s} TP{tp}:',' | '.join(f'n{x[0]} w{x[1]} {x[2]:+.0f}/yr dd{x[3]:.0f}' for x in s),'| random $/yr medians',[np.median([q[k][2] for q in pl]) for k in range(3)],flush=True)

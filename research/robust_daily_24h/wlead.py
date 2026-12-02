# Run 2: cross-market divergence dips. Non-US index closes down (or 2 down) while the US500 cash index rose on its last completed session
# (for Asia: the previous NY session; for Europe: the previous NY session too, to avoid look-ahead). Buy at local decision time, TP/stop in ATR.
import numpy as np, pandas as pd, sys, wmin_grid as G, wsearch as W, intra, sigs
sys.path.insert(0,'/home/user/hd/new'); from eng2 import run2
from wmin_full import st3
spx=W.d['^GSPC'].close; usr=spx.pct_change()
def sig(D,kind):
    c=D.Close; up=c>c.rolling(200).mean()
    us=usr.shift(1).reindex(D.index,method='ffill')   # previous US session (strictly before local close day for Asia/Europe)
    dn=c<c.shift(); dn2=dn&dn.shift(1,fill_value=False)
    x={'dn_usup':dn&(us>0),'dn2_usup':dn2&(us>0),'dn_usup5':dn&(us>0.005),'dn_usdn':dn&(us<0)}[kind]
    return (x&up).fillna(False).values.astype(float)
def run(p,kind,tp,placebo=None):
    z,D=G.load(p); fx,cost=G.MK[p]; sd=sig(D,kind)
    if placebo is not None:
        up=(D.Close>D.Close.rolling(200).mean()).values; rng=np.random.default_rng(placebo); k=int(sd.sum()); sd=np.zeros(len(sd)); sd[rng.choice(np.where(up)[0],k,replace=False)]=1
    di=z['di']; ok=di>=0; dic=np.clip(di,0,None); s=np.where(ok,sd[dic],0).astype(float); allow=ok&(z['since']<5); zz=np.zeros(len(s),np.bool_)
    lot=1000/(z['c'][-1]*fx); scl=z['c'][-1]/z['c']; rec=np.zeros((20000,4)); L=np.zeros(12); L[0]=lot
    r=run2(z['o'],z['h'],z['l'],z['c'],s,allow,z['trend'],zz,zz,z['atr'],0,len(s),1.0,1.0,L,0,tp,3.0,0,fx,cost*0.75,cost*0.25,100000.0,rec,scl,1,0.0,0.0,0.0,zz,zz)
    R=pd.DataFrame(rec[:r[6]],columns=['i0','i1','pnl','k']); R['date']=pd.to_datetime(z['t'][R.i1.astype(int)],unit='m'); return R
MK=['GRXEUR','UKXGBP','JPXJPY','FRXEUR','AUXAUD','HKXHKD']
if __name__=="__main__":
  for kind in ('dn_usup','dn2_usup','dn_usup5','dn_usdn'):
      for tp in (0.3,0.5):
          A=pd.concat([run(p,kind,tp) for p in MK]).sort_values('date'); s=st3(A)
          pl=[st3(pd.concat([run(p,kind,tp,placebo=300+k) for p in MK]).sort_values('date')) for k in range(5)]
          print(f'{kind:9s} TP{tp}:',' | '.join(f'n{x[0]} w{x[1]} {x[2]:+.0f}/yr dd{x[3]:.0f}' for x in s),'| random',[round(np.median([q[j][2] for q in pl])) for j in range(3)],flush=True)

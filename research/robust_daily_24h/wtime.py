# Run 2: max-hold time exit on 3-down quick (TP 0.3, stop 3), 8 indices. Minute 2012-26 + daily 1990-2011.
import numpy as np, pandas as pd, sys, sigs, wmin_grid as G, wsearch as W, wport2 as P, intra
sys.path.insert(0,'/home/user/hd/new'); from eng2 import run2
def mrun(p,tp,mh):
    z,D=G.load(p); fx,cost=G.MK[p]; sd=sigs.make(('downN',3),D,None)
    di=z['di']; ok=di>=0; dic=np.clip(di,0,None); s=np.where(ok,sd[dic],0).astype(float); allow=ok&(z['since']<5); zz=np.zeros(len(s),np.bool_)
    lot=1000/(z['c'][-1]*fx); scl=z['c'][-1]/z['c']; rec=np.zeros((20000,4)); L=np.zeros(12); L[0]=lot
    r=run2(z['o'],z['h'],z['l'],z['c'],s,allow,z['trend'],zz,zz,z['atr'],0,len(s),1.0,1.0,L,0,tp,3.0,mh,fx,cost*0.75,cost*0.25,100000.0,rec,scl,1,0.0,0.0,0.0,zz,zz)
    R=pd.DataFrame(rec[:r[6]],columns=['i0','i1','pnl','k']); R['date']=pd.to_datetime(z['t'][R.i1.astype(int)],unit='m'); return R
def drun(tp,ex):
    out=[]; d=W.d
    for m in ['^GSPC','^NDX','^GDAXI','^FTSE','^N225','^FCHI','^AXJO','^HSI']:
        X=d[m]; D=X.rename(columns=str.title); s=sigs.make(('downN',3),D,None)
        px=X.close.iloc[-1]; lot=0.14*d['^GSPC'].close.iloc[-1]/px; cost=P.CP[m]/100*px
        b=dict(sig='pre',sigarr=s,dirm='long',win='once',step=1.0,stepm=1.0,ne=0,lots=[lot],tp=tp,stop=3.0,exit=ex,addm=1,spread=cost*0.75,slip=cost*0.25)
        r,R=W.dcad.replay(X,b,W.vix,start=P.ST.get(m,'1990-01-02'),end='2012-01-01',path='high_first'); out.append(R)
    return pd.concat(out).sort_values('date')
if __name__=="__main__":
 for tp in (0.3,0.5):
   for days,ex in ((0,'none'),(2,'2day'),(3,'3day'),(5,'5day'),(10,'10day')):
     a=W.stats(drun(tp,ex),'1990-01-01','2012-01-01')
     M=pd.concat([mrun(p,tp,days*1440) for p in G.MK]).sort_values('date'); s=intra.st(M[['date','pnl']])
     print(f'TP{tp} max hold {days}d: 1990-2011 n{a[0]} w{a[1]} {a[2]:+.0f}/yr dd{a[3]:.0f} |',' | '.join(f'n{x[0]} w{x[1]} {x[2]:+.0f}/yr dd{x[3]:.0f}' for x in s),flush=True)

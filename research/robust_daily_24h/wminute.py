import numpy as np, pandas as pd, sys
sys.path.insert(0,'/home/user/hd/new'); from eng2 import run2
def load(p): return dict(np.load(f'/home/user/hd/new/m_{p}.npz' if __import__('os').path.exists(f'/home/user/hd/new/m_{p}.npz') else f'/home/user/hd/m_{p}.npz'))
def dst_check(z):
    t=pd.to_datetime(z['t'],unit='m'); r=pd.Series(np.abs(np.diff(np.log(z['c']),prepend=np.nan)),index=t)
    out={}
    for lab,(a,b) in {'winter Jan':('2023-01-09','2023-01-28'),'summer Jul':('2023-07-10','2023-07-29'),'US-EU mismatch Mar':('2023-03-13','2023-03-24'),'mismatch Mar 2021':('2021-03-15','2021-03-26'),'mismatch Nov 2022':('2022-10-31','2022-11-04')}.items():
        q=r[a:b]; m=q.groupby(q.index.hour*60+q.index.minute).mean(); k=int(m.idxmax()); out[lab]=f'{k//60:02d}:{k%60:02d} UTC'
    return out
def run(p,thr=80,n=10,tp=0.8,stop=3.0,spread=0.40,slip=0.10,lot=0.14,cs=1.0):
    z=load(p); dC,dH,dL=z['dC'],z['dH'],z['dL']; C=pd.Series(dC)
    hh=pd.Series(dH).rolling(n).max(); ll=pd.Series(dL).rolling(n).min(); wr=((hh-C)/(hh-ll).replace(0,np.nan)*-100).values
    up=(C>C.rolling(200).mean()).values; sig_d=np.where((wr<-thr)&up,1,0)
    di=z['di']; ok=di>=0; dic=np.clip(di,0,None); since=z['since']
    s=np.where(ok,sig_d[dic],0).astype(float); allow=ok&(since<5); dec0=ok&(since==0)
    eL=dec0&z['exL_d'][dic]; zz=np.zeros(len(s),np.bool_)
    scl=z['c'][-1]/z['c']; rec=np.zeros((20000,4)); L=np.zeros(12); L[0]=lot
    r=run2(z['o'],z['h'],z['l'],z['c'],s,allow,z['trend'],eL,zz,z['atr'],0,len(s),1.0,1.0,L,0,tp,stop,0,cs,spread,slip,100000.0,rec,scl,1,0.0,0.0,0.0,zz,zz)
    R=pd.DataFrame(rec[:r[6]],columns=['i0','i1','pnl','k']); R['date']=pd.to_datetime(z['t'][R.i1.astype(int)],unit='m')
    return R,r,z
if __name__=='__main__':
    for p,sp,sl,lot in (('SPXUSD',0.40,0.10,0.14),('NSXUSD',1.12,0.30,0.05)):
        R,r,z=run(p,spread=sp,slip=sl,lot=lot); print(p,'DST anchors (open spike should be 14:30 winter, 13:30 summer AND mismatch weeks):',dst_check(z))
        y=R.groupby(R.date.dt.year).pnl.sum().round(0)
        for a,b in (('2012','2024'),('2024','2027')):
            q=R[(R.date>=a)&(R.date<b)]; eq=q.pnl.cumsum(); print(f'  {a}-{b}: n {len(q)} win {(q.pnl>0).mean():.3f} total {q.pnl.sum():.0f} per yr {q.pnl.sum()/((pd.Timestamp(b)-pd.Timestamp(a)).days/365.25 if b!="2027" else 2.9):.0f} drop {(eq-eq.cummax()).min():.0f}')
        print('  float drop all',round(r[1]),'years',y.to_dict())

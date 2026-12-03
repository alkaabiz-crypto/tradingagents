# Run 3 round 1: 3-down quick variants per market. Design = 1990-2011 daily + 2012-19 minute; test = 2020-23, 2024+ minute (frozen).
import numpy as np, pandas as pd, itertools, sigs, wmin_grid as G, wmin_union as U, wsearch as W, wport2 as P
from wmin_full import st3
_r=sigs.raw
def xraw(spec,D):
    if spec[0]=='d3ibs': c=D.Close; dn=(c<c.shift()).astype(int).rolling(3).sum()==3; ibs=(c-D.Low)/(D.High-D.Low); return dn&(ibs<spec[1])
    return _r(spec,D)
sigs.raw=xraw
MD={'SPXUSD':'^GSPC','NSXUSD':'^NDX','GRXEUR':'^GDAXI','UKXGBP':'^FTSE','JPXJPY':'^N225','FRXEUR':'^FCHI','AUXAUD':'^AXJO','HKXHKD':'^HSI'}
def drun(m,spec,filt,tp,stop):
    X=W.d[m]; D=X.rename(columns=str.title); s=sigs.make(spec,D,filt)
    px=X.close.iloc[-1]; lot=1000/px; cost=P.CP[m]/100*px
    b=dict(sig='pre',sigarr=s,dirm='long',win='once',step=1.0,stepm=1.0,ne=0,lots=[lot],tp=tp,stop=stop,exit='none',addm=1,spread=cost*0.75,slip=cost*0.25)
    r,R=W.dcad.replay(X,b,W.vix,start=P.ST.get(m,'1990-01-02'),end='2012-01-01',path='high_first'); return R
def mrun(p,spec,filt,tp,stop,cs=1.0):
    old=G.MK[p]; G.MK[p]=(old[0],old[1]*cs)
    try:
        if filt is None: R=U.run([spec],p,tp,stop)
        else:
            z,D=G.load(p); sd=sigs.make(spec,D,filt); import wmin_grid
            R=G.run((spec,filt,tp,stop,'none','once'),p)
    finally: G.MK[p]=old
    return R
rows=[]
for spec,filt,tp,stop in itertools.product([('downN',3),('d3ibs',0.5),('d3ibs',0.3)],[None,'calm'],[0.2,0.3,0.4],[2.0,3.0]):
    for p,m in MD.items():
        a=W.stats(drun(m,spec,filt,tp,stop),'1990-01-01','2012-01-01'); s=st3(mrun(p,spec,filt,tp,stop))
        rows.append(dict(spec=str(spec),filt=str(filt),tp=tp,stop=stop,mkt=p,old=a[2],olddd=a[3],d1219=s[0][2],dd1219=s[0][3],t2023=s[1][2],dd2023=s[1][3],t24=s[2][2],dd24=s[2][3],n=s[0][0]+s[1][0]+s[2][0],w=s[2][1]))
    print(spec,filt,tp,stop,flush=True)
pd.DataFrame(rows).to_pickle('r3a.pkl')

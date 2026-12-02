# Run 2: pre-holiday long (US500/USTEC): buy at 15:55 NY on the last session before a weekday market holiday, exit TP or after 1 day.
import numpy as np, pandas as pd, sys, wmin_grid as G, wsearch as W, wport2 as P, intra
sys.path.insert(0,'/home/user/hd/new'); from eng2 import run2
def preh(idx):
    idx=pd.DatetimeIndex(idx); nxt=idx[1:]; cur=idx[:-1]
    bd=np.array([np.busday_count(a.date(),b.date()) for a,b in zip(cur,nxt)])   # weekdays between
    s=np.zeros(len(idx)); s[:-1]=(bd>1); return s
gs=W.d['^GSPC']; hol=preh(gs.index); HD=set(gs.index[hol==1])
def mrun(p,tp,mh,placebo=None):
    z,D=G.load(p); fx,cost=G.MK[p]; sd=np.array([1.0 if d in HD else 0.0 for d in D.index])
    if placebo is not None: rng=np.random.default_rng(placebo); k=int(sd.sum()); sd=np.zeros(len(sd)); sd[rng.choice(len(sd),k,replace=False)]=1
    di=z['di']; ok=di>=0; dic=np.clip(di,0,None); s=np.where(ok,sd[dic],0).astype(float); allow=ok&(z['since']<5); zz=np.zeros(len(s),np.bool_)
    lot=1000/(z['c'][-1]*fx); scl=z['c'][-1]/z['c']; rec=np.zeros((20000,4)); L=np.zeros(12); L[0]=lot
    r=run2(z['o'],z['h'],z['l'],z['c'],s,allow,z['trend'],zz,zz,z['atr'],0,len(s),1.0,1.0,L,0,tp,3.0,mh,fx,cost*0.75,cost*0.25,100000.0,rec,scl,1,0.0,0.0,0.0,zz,zz)
    R=pd.DataFrame(rec[:r[6]],columns=['i0','i1','pnl','k']); R['date']=pd.to_datetime(z['t'][R.i1.astype(int)],unit='m'); return R
def drun(m,tp,placebo=None):
    X=W.d[m]; s=np.array([1.0 if d in HD else 0.0 for d in X.index])
    if placebo is not None: rng=np.random.default_rng(placebo); k=int(s.sum()); s=np.zeros(len(s)); s[rng.choice(len(s),k,replace=False)]=1
    px=X.close.iloc[-1]; lot=1000/px; cost=P.CP[m]/100*px
    b=dict(sig='pre',sigarr=s,dirm='long',win='once',step=1.0,stepm=1.0,ne=0,lots=[lot],tp=tp,stop=3.0,exit='2day',addm=1,spread=cost*0.75,slip=cost*0.25)
    r,R=W.dcad.replay(X,b,W.vix,start='1990-01-02',end='2012-01-01',path='high_first'); return R
print('pre-holiday days 1990-2026:',len(HD))
for tp in (0.2,0.3,0.5):
    for p,m in (('SPXUSD','^GSPC'),('NSXUSD','^NDX')):
        a=W.stats(drun(m,tp),'1990-01-01','2012-01-01'); ra=np.median([W.stats(drun(m,tp,placebo=k),'1990-01-01','2012-01-01')[2] for k in range(10)])
        s=intra.st(mrun(p,tp,1440)[['date','pnl']]); rm=[intra.st(mrun(p,tp,1440,placebo=k)[['date','pnl']]) for k in range(10)]
        rmm=[np.median([q[j][2] for q in rm]) for j in range(3)]
        print(f'{p} TP{tp}: 1990-2011 n{a[0]} w{a[1]} {a[2]:+.0f}/yr dd{a[3]:.0f} (random {ra:+.0f}) |',' | '.join(f'n{x[0]} w{x[1]} {x[2]:+.0f}/yr dd{x[3]:.0f}' for x in s),'| random',[round(v) for v in rmm],flush=True)

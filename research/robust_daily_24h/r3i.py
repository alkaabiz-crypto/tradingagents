# Run 3 round 8: does a longer down run (4+, 5+ down closes) at entry give a better trade? -> size-up idea. 3-down TP 0.4, stop 3.
import numpy as np, pandas as pd, wmin_grid as G, wmin_union as U, wsearch as W, wport2 as P, intra, sigs
def runlen(c):
    dn=(c<c.shift()).astype(int); return dn.groupby((dn==0).cumsum()).cumsum()
rows=[]
for p in G.MK:
    z,D=G.load(p); R=U.run([('downN',3)],p,0.4,3.0); rl=runlen(D.Close).values; R['rl']=rl[z['di'][R.i0.astype(int)]]; rows.append(R)
M=pd.concat(rows).sort_values('date')
out=[]
for m in ['^GSPC','^NDX','^GDAXI','^FTSE','^N225','^FCHI','^AXJO','^HSI']:
    X=W.d[m]; D=X.rename(columns=str.title); s=sigs.make(('downN',3),D,None); px=X.close.iloc[-1]; lot=1000/px; cost=P.CP[m]/100*px
    b=dict(sig='pre',sigarr=s,dirm='long',win='once',step=1.0,stepm=1.0,ne=0,lots=[lot],tp=0.4,stop=3.0,exit='none',addm=1,spread=cost*0.75,slip=cost*0.25)
    r,R=W.dcad.replay(X,b,W.vix,start=P.ST.get(m,'1990-01-02'),end='2012-01-01',path='high_first'); R['rl']=runlen(D.Close).values[(R.i0.astype(int)//4)]; out.append(R)
Dd=pd.concat(out); Dd['date']=pd.DatetimeIndex(Dd.date)
for name,T,eras in (('daily',Dd,(('1990','2012'),)),('minute',M,(('2012','2020'),('2020','2024'),('2024','2027')))):
    for a,b in eras:
        q=T[(T.date>=a)&(T.date<b)]
        print(name,a,{k:(len(g),round(g.pnl.mean(),2),round((g.pnl>0).mean(),2)) for k,g in q.groupby(q.rl.clip(upper=5))})
# size-up rule: 2x lot when run >= 4 (or 5)
for k in (4,5):
    for name,T in (('daily',Dd),('minute',M)):
        T2=T.assign(pnl=np.where(T.rl>=k,2*T.pnl,T.pnl)).sort_values('date')
        if name=='daily': a=W.stats(T2,'1990-01-01','2012-01-01'); print(f'2x at {k}+ daily 1990-2011 {a[2]:+.0f}/yr dd{a[3]:.0f}')
        else: print(f'2x at {k}+ minute',[(x[2],x[3]) for x in intra.st(T2[['date','pnl']])])
print('base minute',[(x[2],x[3]) for x in intra.st(M[['date','pnl']])]); a=W.stats(Dd.sort_values('date'),'1990-01-01','2012-01-01'); print('base daily',a[2],a[3])

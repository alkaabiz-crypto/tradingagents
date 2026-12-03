# Run 3 round 2: earlier entry. At T minutes before the local decision time, if the previous 2 closes were down, the index was above its 200-day
# (yesterday), and price is below yesterday's close (3rd down day forming), buy; TP 0.3/0.4 ATR, stop 3 ATR, hold until TP/stop. Compare T=0 (current rule).
import numpy as np, pandas as pd, sys, wmin_grid as G, intra
sys.path.insert(0,'/home/user/hd/new'); from eng2 import run2
def run(p,tb,tp,placebo=None):
    z,mm,day,up,atr,pc,D,o0,dec=intra.prep(p); fx,cost=G.MK[p]; T=dec-tb; C=z['c']
    c=D.Close; dn=(c<c.shift()); d2=(dn&dn.shift(1,fill_value=False)).shift(1).fillna(False)   # yesterday and the day before were down
    dser=pd.DatetimeIndex(day); ok=(mm==T)
    d2m=d2.reindex(dser).fillna(False).values; upm=up.reindex(dser).fillna(False).values; pcm=pc.reindex(dser).values
    s=(ok&d2m&upm&(C<pcm)).astype(float)
    if placebo is not None:
        cand=np.where(ok&upm)[0]; n=int(s.sum()); rng=np.random.default_rng(placebo); s=np.zeros(len(s)); s[rng.choice(cand,n,replace=False)]=1
    allow=ok.copy(); zz=np.zeros(len(s),np.bool_)
    lot=1000/(C[-1]*fx); scl=C[-1]/C; rec=np.zeros((20000,4)); L=np.zeros(12); L[0]=lot
    r=run2(z['o'],z['h'],z['l'],C,s,allow,z['trend'],zz,zz,z['atr'],0,len(s),1.0,1.0,L,0,tp,3.0,0,fx,cost*0.75,cost*0.25,100000.0,rec,scl,1,0.0,0.0,0.0,zz,zz)
    R=pd.DataFrame(rec[:r[6]],columns=['i0','i1','pnl','k']); R['date']=pd.to_datetime(z['t'][R.i1.astype(int)],unit='m'); return R
for tp in (0.3,0.4):
    for tb in (0,30,60,120):
        A=pd.concat([run(p,tb,tp) for p in G.MK]).sort_values('date'); s=intra.st(A[['date','pnl']])
        pl=[intra.st(pd.concat([run(p,tb,tp,placebo=k) for p in G.MK]).sort_values('date')[['date','pnl']]) for k in range(5)]
        print(f'TP{tp} T-{tb}m:',' | '.join(f'n{x[0]} w{x[1]} {x[2]:+.0f}/yr dd{x[3]:.0f}' for x in s),'| rnd',[round(np.median([q[j][2] for q in pl])) for j in range(3)],flush=True)

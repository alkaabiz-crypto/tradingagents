# Round 60c: non-US 3-down legs (TP 0.8, stop 3, once) only on days when the index is above its own 200-day AND US500 is below its 200-day. Minute CFD 2012-26, per $1k, + random days with the same condition.
import numpy as np, pandas as pd, sigs, wmin_grid as G, intra
zs,Ds=G.load('SPXUSD'); us=(Ds.Close<Ds.Close.rolling(200).mean())
def cond(D):
    u=us.reindex(D.index,method='ffill').fillna(False).values; c=D.Close; return (c>c.rolling(200).mean()).values&u
orig=sigs.make
def f(R):
    s=intra.st(R[R.date>='2012'][['date','pnl']]); return ' | '.join(f'n{x[0]} w{x[1]} {x[2]:+.0f} dd{x[3]:.0f}' for x in s)
tot=[];rt={0:[],1:[],2:[]}
for p in ('UKXGBP','FRXEUR','JPXJPY','GRXEUR','AUXAUD','HKXHKD'):
    z,D=G.load(p); cd=cond(D); base=(sigs.raw(('downN',3),D).fillna(False).values)&cd
    sigs.make=lambda *a,**k: base.astype(float); R=G.run((('downN',3),None,0.8,3.0,'none','once'),p); tot.append(R)
    rr=[]
    for k in range(3):
        rng=np.random.default_rng(1500+k); s2=np.zeros(len(base)); s2[rng.choice(np.where(cd)[0],int(base.sum()),replace=False)]=1
        sigs.make=lambda *a,**kw: s2; Q=G.run((('downN',3),None,0.8,3.0,'none','once'),p); rt[k].append(Q); rr.append(round(Q.pnl.sum()))
    sigs.make=orig
    print(f'{p}: US-below days {cd.sum()} | {f(R)} | total {R.pnl.sum():+.0f} vs rand {rr}',flush=True)
print('ALL 6:',f(pd.concat(tot)))
for k in rt: print(' rand',k,f(pd.concat(rt[k])))

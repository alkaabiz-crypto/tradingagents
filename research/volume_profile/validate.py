import numpy as np, pandas as pd, core, setups, entfeat
import search2 as search
_cache={}
def get(p):
    if p not in _cache:
        B=core.build(p); E=setups.gen(B); names,F=search.filters(B); _cache[p]=(B,E,names,F)
    return _cache[p]
def trades(p,setup,dr,stop,tgt,f1,f2,B=None,E=None):
    B,E,names,F=get(p); D=B['D']; g=E[(E.setup==setup)&(E.dir==dr)].reset_index(drop=True)
    en,G=entfeat.efeat(B,g); allf=dict(zip(names,F[g.d.values].T)); allf.update(dict(zip(en,G.T)))
    m=allf[f1]&allf[f2]; g=g[m].reset_index(drop=True)
    atr=D.atr.values[g.d.values]
    if stop.startswith('reel'): sv=np.full(len(g),float(stop[4:])); tv=np.full(len(g),float(tgt[:-2]))
    else: s=float(stop[:-3]); r=float(tgt[:-1]); sv=atr*s; tv=atr*s*r
    cst=sum(core.COST[p][:2])
    pnl,o,kx=core.sim(B['H'],B['L'],B['C'],g.d.values.astype(np.int64),g.k.values.astype(np.int64),np.full(len(g),dr,np.int64),g.px.values.astype(float),sv,tv,B['nt']-1,cst,g.ib.values.astype(np.int64))
    g['date']=D.index[g.d.values]; g['pnl_pts']=pnl; g['out']=o; g['stop_pts']=sv; g['tgt_pts']=tv; g['hold_min']=kx-g.k.values
    return g
def report(p,*a,risk_usd=None):
    g=trades(p,*a); c=core.COST[p]; lot=c[3]
    if risk_usd: lot=max(lot,np.round(risk_usd/(g.stop_pts.median()*c[2])/0.01)*0.01)
    g['usd']=g.pnl_pts*c[2]*lot
    eq=g.set_index('date').usd.cumsum(); dd=(eq-eq.cummax()).min()
    yr=g.groupby(g.date.dt.year).agg(n=('usd','size'),wr=('usd',lambda x:(x>0).mean()),usd=('usd','sum'))
    return g,dict(n=len(g),wr=(g.usd>0).mean(),usd=g.usd.sum(),dd=dd,lot=lot,per_yr=g.usd.sum()/15,avg_hold=g.hold_min.median()),yr
def placebo(p,setup,dr,stop,tgt,f1,f2,nrep=200,seed=1):
    """Same trade days + same bracket, but random entry minute in the session -> where does the real win rate sit?"""
    B,E,names,F=get(p); g=trades(p,setup,dr,stop,tgt,f1,f2); rng=np.random.default_rng(seed); real=(g.pnl_pts>0).mean(); realp=g.pnl_pts.mean()
    cst=sum(core.COST[p][:2]); kend=B['nt']-1; wr=[]; pm=[]
    for _ in range(nrep):
        k=rng.integers(0,kend-30,len(g)); px=B['C'][g.d.values,k].astype(float)
        pnl,o,kx=core.sim(B['H'],B['L'],B['C'],g.d.values.astype(np.int64),k.astype(np.int64),np.full(len(g),dr,np.int64),px,g.stop_pts.values,g.tgt_pts.values,kend,cst,np.zeros(len(g),np.int64))
        wr.append((pnl>0).mean()); pm.append(pnl.mean())
    return real,np.mean(wr),np.mean(np.array(wr)>=real),realp,np.mean(pm),np.mean(np.array(pm)>=realp)

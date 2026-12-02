import numpy as np, pandas as pd, core, multiday, sys
from math import comb
def bsf(k,n,p): return sum(comb(n,i)*p**i*(1-p)**(n-i) for i in range(k,n+1))
_c={}
def get(p):
    if p not in _c:
        B=core.build(p); n,F=multiday.tfilters(B); _c[p]=(B,dict(zip(n,F.T)))
    return _c[p]
def trades(p,dr,s,r,h,f1,f2,days=None):
    B,F=get(p); D=B['D']; cst=sum(core.COST[p][:2]); atr_t=np.r_[D.atr.values[1:],np.nan]
    ok=np.isfinite(D.atr.values)&(np.arange(len(D))<len(D)-1)
    d0=np.flatnonzero(ok&F[f1]&F[f2]) if days is None else days
    sv=atr_t[d0]*s
    pnl,hold=multiday.simm(B['H'],B['L'],B['C'],B['O'],d0.astype(np.int64),np.full(len(d0),dr,np.int64),sv,sv*r,h,cst,B['scl'])
    return pd.DataFrame({'date':D.index[d0],'pnl':pnl,'hold':hold,'stop':sv})
def full(p,dr,s,r,h,f1,f2,lot=None):
    g=trades(p,dr,s,r,h,f1,f2); c=core.COST[p]; lot=lot or c[3]; g['usd']=g.pnl*c[2]*lot
    eq=g.usd.cumsum(); dd=(eq-eq.cummax()).min()
    B,F=get(p); ok=np.flatnonzero(np.isfinite(B['D'].atr.values)&(np.arange(len(B['D']))<len(B['D'])-1))
    base=trades(p,dr,s,r,h,'all','all'); bw=(base.pnl>0).mean()
    k=(g.pnl>0).sum(); n=len(g); pv=bsf(k,n,bw)
    # placebo: random days (same count per year), same direction/bracket
    rng=np.random.default_rng(7); yrs=B['D'].index.year.values; pw=[]
    for _ in range(300):
        dd_=np.concatenate([rng.choice(ok[yrs[ok]==y],c_,replace=False) for y,c_ in g.date.dt.year.value_counts().items()])
        pw.append((trades(p,dr,s,r,h,None,None,np.sort(dd_)).pnl>0).mean())
    pw=np.array(pw); wr=k/n
    print(f'{p} dir{dr} stop{s}ATR R{r} max{h}d {f1}&{f2}: n={n} win={wr:.2f} base={bw:.2f} binom_p={pv:.1e} placebo_win={pw.mean():.2f} placebo_p={np.mean(pw>=wr):.3f} usd@{lot}lot={g.usd.sum():.0f} drop={dd:.0f} stop_pts_med={g.stop.median():.1f} hold_med={g.hold.median()}')
    print(g.groupby(g.date.dt.year).agg(n=('usd','size'),win=('usd',lambda x:(x>0).mean()),usd=('usd','sum')).round(2).T.to_string())
    return g
if __name__=='__main__':
    a=sys.argv[1:]; full(a[0],int(a[1]),float(a[2]),float(a[3]),int(a[4]),a[5],a[6])

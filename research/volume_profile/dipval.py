import numpy as np, pandas as pd, core, multiday, dipbr, sys
p,sig,s,r,h=sys.argv[1],sys.argv[2],float(sys.argv[3]),float(sys.argv[4]),int(sys.argv[5])
B=core.build(p); D=B['D']; cst=sum(core.COST[p][:2]); atr_t=np.r_[D.atr.values[1:],np.nan]; ok=np.isfinite(atr_t)&(np.arange(len(D))<len(D)-1)
S=dipbr.sigs(B); d0=np.flatnonzero(S[sig]&ok)
def go(d): 
    sv=atr_t[d]*s; return multiday.simm(B['H'],B['L'],B['C'],B['O'],d.astype(np.int64),np.ones(len(d),np.int64),sv,sv*r,h,cst,B['scl'])
pnl,hold=go(d0); c=core.COST[p]; usd=pnl*c[2]*c[3]; eq=np.cumsum(usd); dd=(eq-np.maximum.accumulate(eq)).min()
yr=D.index.year.values; okd=np.flatnonzero(ok); rng=np.random.default_rng(5); pw=[]; pa=[]
for _ in range(300):
    dd_=np.sort(np.concatenate([rng.choice(okd[yr[okd]==y],k,replace=False) for y,k in pd.Series(yr[d0]).value_counts().items()]))
    q,_=go(dd_); pw.append((q>0).mean()); pa.append(q.mean())
pw=np.array(pw); pa=np.array(pa)
print(f'{p} {sig} stop {s}ATR R{r} max{h}d: n={len(d0)} win={(pnl>0).mean():.2f} avg={pnl.mean():.1f}pts usd@min={usd.sum():.0f} drop={dd:.0f} hold_med={np.median(hold)} | placebo win={pw.mean():.2f} p={np.mean(pw>=(pnl>0).mean()):.3f} avg={pa.mean():.1f} p={np.mean(pa>=pnl.mean()):.3f}')
print(pd.DataFrame({'y':yr[d0],'u':usd,'w':pnl>0}).groupby('y').agg(n=('u','size'),win=('w','mean'),usd=('u','sum')).round(1).T.to_string())

import numpy as np, pandas as pd, core, ict, sys
def trades(p,tf,kz,ref,entry,f,target,side):
    B=core.build(p); D=B['D']; H,L,C,O=B['H'],B['L'],B['C'],B['O']
    on_hi=H[:,0:420].max(1).astype(float); on_lo=L[:,0:420].min(1).astype(float)
    r=(D.pc/D.c.shift(1)).values; pd_hi=(np.r_[np.nan,H[:-1].max(1)]*r).astype(float); pd_lo=(np.r_[np.nan,L[:-1].min(1)]*r).astype(float)
    kzs={'ny_kz':(420,660),'london_kz':(120,300),'ny_am':(570,690)}; refs={'on':(on_hi,on_lo,1),'pdhl':(pd_hi,pd_lo,1),'none':(on_hi,on_lo,0)}
    em={'ote':0,'fvg':1,'ob':2}[entry]; tm=['leg_low','ext0.27','ext0.62','1R','2R'].index(target)
    rh,rl,u=refs[ref]; T=ict.scan(H,L,C,O,tf,*kzs[kz],720,rh,rl,f,em,tm,np.nanmedian(D.atr.values)*0.02,u)
    if side: T=T[T[:,1]==side]
    cst=sum(core.COST[p][:2])*(1.5 if p in ('SPXUSD','NSXUSD') else 1.0)
    d=T[:,0].astype(np.int64); dr=T[:,1].astype(np.int64); k=T[:,2].astype(np.int64); sv=np.abs(T[:,4]-T[:,3]); tv=np.abs(T[:,5]-T[:,3])
    pnl,o,kx=core.sim(H,L,C,d,k,dr,T[:,3],sv,tv,B['nt']-61,cst,np.ones(len(d),np.int64))
    rng=np.random.default_rng(3); pw=[]; pp=[]
    k0,k1=kzs[kz]
    for _ in range(300):
        kr=rng.integers(k0,720,len(d)); px=C[d,kr].astype(float)
        p2,_,_=core.sim(H,L,C,d,kr.astype(np.int64),dr,px,sv,tv,B['nt']-61,cst,np.zeros(len(d),np.int64)); pw.append((p2>0).mean()); pp.append(p2.mean())
    pw=np.array(pw); pp=np.array(pp); c=core.COST[p]
    usd=pnl*c[2]*c[3]; eq=np.cumsum(usd); dd=(eq-np.maximum.accumulate(eq)).min(); yr=D.index.year.values[d]
    print(f'{p} {tf}m {kz} {ref} {entry} {f} {target} side{side}: n={len(d)} win={(pnl>0).mean():.2f} avg={pnl.mean():.2f}pts | placebo(random time, same days/dir/bracket) win={pw.mean():.2f} p={np.mean(pw>=(pnl>0).mean()):.3f} avg={pp.mean():.2f} p_avg={np.mean(pp>=pnl.mean()):.3f} | usd@min lot={usd.sum():.0f} drop={dd:.0f} rr={np.median(tv/sv):.2f}')
    print(pd.DataFrame({'y':yr,'u':usd,'w':pnl>0}).groupby('y').agg(n=('u','size'),win=('w','mean'),usd=('u','sum')).round(2).T.to_string())
if __name__=='__main__':
    a=sys.argv[1:]; trades(a[0],int(a[1]),a[2],a[3],a[4],float(a[5]),a[6],int(a[7]))

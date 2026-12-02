# ICT / Smart-Money rules, mechanical version (tradingagents). Window 00:00-17:00 New York, DST-safe histdata.
# Bearish (mirror for bullish): in the kill zone, price sweeps a liquidity level (overnight high or prior-day high),
# then a displacement leg down leaves a fair value gap (3-bar FVG) = market-structure shift. Leg = sweep high H -> running low Lw.
# Entry: limit SELL in the OTE zone (Lw + f*(H-Lw), f=0.62/0.705/0.79) or at the FVG top or the order block (last up-candle open).
# Stop: just above H. Target: back to Lw (leg low) or -0.27 / -0.62 extension, or fixed 1R/2R. Entry valid until 12:00 NY. Exit by 16:00 NY.
import numpy as np, pandas as pd, numba as nb, sys, core
core.WIN['idx']=(0,1020); core.WIN['fx']=(0,1020)
@nb.njit(cache=True)
def scan(H,L,C,O,tf,kz0,kz1,lastk,ref_hi,ref_lo,f_ote,emode,tmode,buf,useref):
    nd=H.shape[0]; nt=H.shape[1]; nb_=nt//tf
    out=np.full((nd*2,6),np.nan)   # d, dir, kfill(min idx), entry, stop, target
    m=0
    for d in range(nd):
        if not np.isfinite(ref_hi[d]): continue
        # build tf bars
        bh=np.empty(nb_); bl=np.empty(nb_); bo=np.empty(nb_); bc=np.empty(nb_)
        for b in range(nb_):
            bh[b]=H[d,b*tf:(b+1)*tf].max(); bl[b]=L[d,b*tf:(b+1)*tf].min(); bo[b]=O[d,b*tf]; bc[b]=C[d,(b+1)*tf-1]
        for dr in (-1,1):
            swept=-1; ext=np.nan
            done=False
            for b in range(kz0//tf,min(kz1//tf,nb_)):
                if swept<0:
                    if useref==0:
                        swept=b; ext=bh[b] if dr<0 else bl[b]
                    elif dr<0 and bh[b]>ref_hi[d]: swept=b; ext=bh[b]
                    elif dr>0 and bl[b]<ref_lo[d]: swept=b; ext=bl[b]
                    continue
                # update extreme while no FVG yet
                if dr<0 and bh[b]>ext: ext=bh[b]
                if dr>0 and bl[b]<ext: ext=bl[b]
                if b-2<=swept: continue
                fvg=(bl[b-2]>bh[b]) if dr<0 else (bh[b-2]<bl[b])
                if not fvg: continue
                # leg & entry search
                hi_=ext; lw=bl[b] if dr<0 else bh[b]
                for q in range(b-2,b+1):
                    if dr<0 and bl[q]<lw: lw=bl[q]
                    if dr>0 and bh[q]>lw: lw=bh[q]
                fvg_edge=bl[b-2] if dr<0 else bh[b-2]
                ob=np.nan
                for q in range(b-2,swept-1,-1):
                    if (dr<0 and bc[q]>bo[q]) or (dr>0 and bc[q]<bo[q]): ob=bo[q]; break
                for j in range((b+1)*tf,lastk):
                    if emode==0: lvl=lw+f_ote*(hi_-lw)
                    elif emode==1: lvl=fvg_edge
                    else: lvl=ob
                    if not np.isfinite(lvl): break
                    if dr<0 and H[d,j]>hi_: break
                    if dr>0 and L[d,j]<hi_: break
                    hit=(H[d,j]>=lvl) if dr<0 else (L[d,j]<=lvl)
                    if hit:
                        px=max(lvl,O[d,j]) if dr<0 else min(lvl,O[d,j])
                        st=hi_-dr*buf; leg=abs(hi_-lw); risk=abs(st-px)
                        if risk<=0 or leg<=0: break
                        if tmode==0: tg=lw
                        elif tmode==1: tg=lw+dr*0.27*leg
                        elif tmode==2: tg=lw+dr*0.62*leg
                        elif tmode==3: tg=px+dr*risk
                        else: tg=px+dr*2*risk
                        if dr*(tg-px)<=0: break
                        out[m,0]=d; out[m,1]=dr; out[m,2]=j; out[m,3]=px; out[m,4]=st; out[m,5]=tg; m+=1
                        break
                    if dr<0 and L[d,j]<lw: lw=L[d,j]
                    if dr>0 and H[d,j]>lw: lw=H[d,j]
                done=True; break
    return out[:m]
def run(p, out_rows):
    B=core.build(p); D=B['D']; H,L,C,O=B['H'],B['L'],B['C'],B['O']; a=B['a']
    cst=sum(core.COST[p][:2])*(1.5 if p in ('SPXUSD','NSXUSD') else 1.0)
    # overnight range 00:00-07:00 NY of the same day; prior day's 00:00-17:00 high/low
    on_hi=H[:,0:420].max(1).astype(float); on_lo=L[:,0:420].min(1).astype(float)
    r=(D.pc/D.c.shift(1)).values; pd_hi=(np.r_[np.nan,H[:-1].max(1)]*r).astype(float); pd_lo=(np.r_[np.nan,L[:-1].min(1)]*r).astype(float)
    atr=D.atr.values; yr=D.index.year.values
    kzs={'ny_kz':(420,660),'london_kz':(120,300),'ny_am':(570,690)}
    for tf in (1,5,15):
        for kzn,(k0,k1) in kzs.items():
            for refn,(rh,rl,useref) in {'on':(on_hi,on_lo,1),'pdhl':(pd_hi,pd_lo,1),'none':(on_hi,on_lo,0)}.items():
                for emode,ename,fs in ((0,'ote',(0.62,0.705,0.79)),(1,'fvg',(0,)),(2,'ob',(0,))):
                    for f in fs:
                        for tmode,tname in enumerate(['leg_low','ext0.27','ext0.62','1R','2R']):
                            buf=np.nanmedian(atr)*0.02
                            T=scan(H,L,C,O,tf,k0,k1,720,rh,rl,f,emode,tmode,buf,useref)
                            if len(T)<30: continue
                            d=T[:,0].astype(np.int64); dr=T[:,1].astype(np.int64); k=T[:,2].astype(np.int64)
                            pnl,o,kx=core.sim(H,L,C,d,k,dr,T[:,3],np.abs(T[:,4]-T[:,3]),np.abs(T[:,5]-T[:,3]),B['nt']-61,cst,np.ones(len(d),np.int64))
                            y=yr[d]; rr=np.abs(T[:,5]-T[:,3])/np.abs(T[:,4]-T[:,3]); riskpts=np.abs(T[:,4]-T[:,3])
                            for side in (-1,1,0):
                                ms=(dr==side) if side else np.ones(len(d),bool)
                                def st_(m): 
                                    m=m&ms; return (m.sum(),(pnl[m]>0).mean() if m.sum() else np.nan,pnl[m].mean() if m.sum() else np.nan)
                                row=[p,tf,kzn,refn,ename,f,tname,side]
                                for m in (y>0,y<2024,y>=2024,y<2020,y>=2020): row+=list(st_(m))
                                row+=[np.median(rr[ms]) if ms.sum() else np.nan,np.median(riskpts[ms]) if ms.sum() else np.nan]
                                out_rows.append(row)
    print(p,len(out_rows),flush=True)
COLS=['mkt','tf','kz','ref','entry','f','target','side']+[f'{a}_{b}' for b in ('all','pre','post','a','b') for a in ('n','wr','avg')]+['rr_med','risk_pts_med']
if __name__=='__main__':
    rows=[]
    for p in sys.argv[2:]: run(p,rows)
    R=pd.DataFrame(rows,columns=COLS); R.to_pickle(f'/home/user/hd/vp/ict_{sys.argv[1]}.pkl')
    R['wr_min']=R[['wr_pre','wr_post','wr_a','wr_b']].min(axis=1); pd.set_option('display.width',250)
    print(R.sort_values('wr_min',ascending=False).head(20).round(2).to_string())

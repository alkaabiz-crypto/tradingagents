# ICT daily-level version (tradingagents): daily liquidity sweeps (turtle soup), daily FVG + OTE retrace entries.
# Paths resolved on 1-min bars (00:00-17:00 NY each day), multi-day holds, Exness costs.
import numpy as np, pandas as pd, numba as nb, sys, core
core.WIN['idx']=(0,1020); core.WIN['fx']=(0,1020)
@nb.njit(cache=True)
def simx(H,L,C,O,d0,k0,dirn,px,stop,tgt,maxd,cost,ib,scl):
    nd,nt=H.shape; n=len(d0); pnl=np.zeros(n); hold=np.zeros(n)
    for i in range(n):
        s=px[i]-dirn[i]*stop[i]; t=px[i]+dirn[i]*tgt[i]; done=False; d=d0[i]; j0=k0[i]
        if ib[i]==1 and ((dirn[i]>0 and L[d,j0]<=s) or (dirn[i]<0 and H[d,j0]>=s)):
            pnl[i]=-stop[i]-cost; continue
        for dd in range(d,min(nd,d+maxd+1)):
            js=j0+1 if dd==d else 0
            f=scl[d]/scl[dd]
            if dd>d:
                o=O[dd,0]*f
                if dirn[i]*(o-s)<=0 or dirn[i]*(o-t)>=0: pnl[i]=dirn[i]*(o-px[i]); done=True; hold[i]=dd-d; break
            for j in range(js,nt):
                if dirn[i]>0:
                    if L[dd,j]*f<=s: pnl[i]=s-px[i]; done=True; break
                    if H[dd,j]*f>=t: pnl[i]=t-px[i]; done=True; break
                else:
                    if H[dd,j]*f>=s: pnl[i]=px[i]-s; done=True; break
                    if L[dd,j]*f<=t: pnl[i]=px[i]-t; done=True; break
            if done: hold[i]=dd-d; break
        if not done:
            dl=min(nd-1,d+maxd); pnl[i]=dirn[i]*(C[dl,nt-1]*scl[d]/scl[dl]-px[i]); hold[i]=dl-d
        pnl[i]-=cost
    return pnl,hold
def run(p,rows):
    B=core.build(p); D=B['D']; H,L,C,O=B['H'],B['L'],B['C'],B['O']; nd,nt=H.shape; scl=B['scl']
    cst=sum(core.COST[p][:2]); yr=D.index.year.values
    dh=D.h.values/scl; dl=D.l.values/scl; dc=D.c.values/scl; atr=D.atr.values/scl   # raw (unscaled) daily values; atr uses prior days
    rawH=H/scl[:,None]; rawL=L/scl[:,None]; rawO=O/scl[:,None]
    for N in (5,10,20):
        ph_=pd.Series(dh).rolling(N).max().shift(1).values; pl_=pd.Series(dl).rolling(N).min().shift(1).values
        for mode in ('soup','fvg_ote'):
            for f in ((0,) if mode=='soup' else (0.62,0.705,0.79)):
                for tgt in ('1R','2R','leg'):
                    for maxd in (1,3,5,10):
                        T=[]
                        for i in range(N+1,nd-1):
                            if not np.isfinite(atr[i]): continue
                            for dr in (-1,1):
                                swept=(dh[i]>ph_[i] and dc[i]<ph_[i]) if dr<0 else (dl[i]<pl_[i] and dc[i]>pl_[i])
                                if not swept: continue
                                ext=dh[i] if dr<0 else dl[i]; buf=0.05*atr[i]
                                if mode=='soup':
                                    px=dc[i]; st=abs(ext-px)+buf; tg=st*(1 if tgt=='1R' else 2) if tgt!='leg' else abs(px-(pl_[i] if dr<0 else ph_[i]))
                                    if tg>0: T.append((i,nt-1,dr,px*scl[i],st*scl[i],tg*scl[i],0))
                                else:
                                    k=-1
                                    for kk in range(i+2,min(i+5,nd-1)):
                                        if (dl[kk-2]>dh[kk]) if dr<0 else (dh[kk-2]<dl[kk]): k=kk; break
                                    if k<0: continue
                                    lw=dl[i:k+1].min() if dr<0 else dh[i:k+1].max(); lvl=lw+f*(ext-lw)
                                    for dd in range(k+1,min(k+6,nd-1)):
                                        if dr<0: jj=np.flatnonzero(rawH[dd]>=lvl); bad=np.flatnonzero(rawH[dd]>ext)
                                        else: jj=np.flatnonzero(rawL[dd]<=lvl); bad=np.flatnonzero(rawL[dd]<ext)
                                        if len(bad) and (not len(jj) or bad[0]<jj[0]): break
                                        if len(jj):
                                            j=jj[0]; px=max(lvl,rawO[dd,j]) if dr<0 else min(lvl,rawO[dd,j]); st=abs(ext-dr*buf-px)
                                            tg=st*(1 if tgt=='1R' else 2) if tgt!='leg' else abs(px-lw)
                                            if tg>0 and st>0: T.append((dd,j,dr,px*scl[dd],st*scl[dd],tg*scl[dd],1))
                                            break
                        if len(T)<30: continue
                        T=np.array(T)
                        pnl,hold=simx(H,L,C,O,T[:,0].astype(np.int64),T[:,1].astype(np.int64),T[:,2].astype(np.int64),T[:,3],T[:,4],T[:,5],maxd,cst,T[:,6].astype(np.int64),scl)
                        d=T[:,0].astype(int); y=yr[d]; dr_=T[:,2]
                        for side in (-1,1,0):
                            ms=(dr_==side) if side else np.ones(len(d),bool); row=[p,N,mode,f,tgt,maxd,side]
                            for m in (y>0,y<2024,y>=2024,y<2020,y>=2020):
                                m=m&ms; row+=[m.sum(),(pnl[m]>0).mean() if m.sum() else np.nan,pnl[m].mean() if m.sum() else np.nan]
                            row+=[np.median(T[ms,4]) if ms.sum() else np.nan]
                            rows.append(row)
    print(p,len(rows),flush=True)
COLS=['mkt','N','mode','f','target','maxd','side']+[f'{a}_{b}' for b in ('all','pre','post','a','b') for a in ('n','wr','avg')]+['stop_pts_med']
if __name__=='__main__':
    rows=[]
    for p in sys.argv[1:]: run(p,rows)
    R=pd.DataFrame(rows,columns=COLS); R.to_pickle('/home/user/hd/vp/ictd.pkl')
    R['wr_min']=R[['wr_pre','wr_post','wr_a','wr_b']].min(axis=1); pd.set_option('display.width',250)
    print(R.sort_values('wr_min',ascending=False).head(20).round(2).to_string())

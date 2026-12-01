# ICT daily-level version (tradingagents): daily liquidity sweeps (turtle soup), daily FVG + OTE retrace entries.
# Paths resolved on 1-min bars (00:00-17:00 NY each day), multi-day holds, Exness costs.
import numpy as np, pandas as pd, numba as nb, sys, core
core.WIN['idx']=(0,1020); core.WIN['fx']=(0,1020)
@nb.njit(cache=True)
def simx(H,L,C,O,d0,k0,dirn,px,stop,tgt,maxd,cost,ib):
    nd,nt=H.shape; n=len(d0); pnl=np.zeros(n); hold=np.zeros(n)
    for i in range(n):
        s=px[i]-dirn[i]*stop[i]; t=px[i]+dirn[i]*tgt[i]; done=False; d=d0[i]; j0=k0[i]
        if ib[i]==1 and ((dirn[i]>0 and L[d,j0]<=s) or (dirn[i]<0 and H[d,j0]>=s)):
            pnl[i]=-stop[i]-cost; continue
        for dd in range(d,min(nd,d+maxd+1)):
            js=j0+1 if dd==d else 0
            if dd>d:
                o=O[dd,0]
                if dirn[i]*(o-s)<=0 or dirn[i]*(o-t)>=0: pnl[i]=dirn[i]*(o-px[i]); done=True; hold[i]=dd-d; break
            for j in range(js,nt):
                if dirn[i]>0:
                    if L[dd,j]<=s: pnl[i]=s-px[i]; done=True; break
                    if H[dd,j]>=t: pnl[i]=t-px[i]; done=True; break
                else:
                    if H[dd,j]>=s: pnl[i]=px[i]-s; done=True; break
                    if L[dd,j]<=t: pnl[i]=px[i]-t; done=True; break
            if done: hold[i]=dd-d; break
        if not done:
            dl=min(nd-1,d+maxd); pnl[i]=dirn[i]*(C[dl,nt-1]-px[i]); hold[i]=dl-d
        pnl[i]-=cost
    return pnl,hold
def run(p,rows):
    B=core.build(p); D=B['D']; H,L,C,O=B['H'],B['L'],B['C'],B['O']; nd,nt=H.shape
    cst=sum(core.COST[p][:2]); atr=D.atr.values; yr=D.index.year.values
    # daily bars in a common scale: rescale with the same factors core used (pc/ c.shift)
    r=(D.pc/D.c.shift(1)).fillna(1).values
    dh=D.h.values; dl=D.l.values; dc=D.c.values
    def prior(arr,i,n_,f):  # previous n_ days of arr, rescaled into day i's units
        fac=np.cumprod(r[i-n_+1:i+1][::-1])[::-1]  # factor to bring day i-n_.. i-1 into day i's scale
        return f(arr[i-n_:i]*fac)
    for N in (5,10,20):
        for mode in ('soup','fvg_ote'):
            for f in ((0,) if mode=='soup' else (0.62,0.705,0.79)):
                for tgt in ('1R','2R','leg'):
                    for maxd in (1,3,5,10):
                        T=[]
                        for i in range(N+1,nd-1):
                            if not np.isfinite(atr[i]): continue
                            ph=prior(dh,i,N,np.max); pl=prior(dl,i,N,np.min)
                            for dr in (-1,1):
                                swept=(dh[i]>ph and dc[i]<ph) if dr<0 else (dl[i]<pl and dc[i]>pl)
                                if not swept: continue
                                ext=dh[i] if dr<0 else dl[i]; buf=0.05*atr[i]
                                if mode=='soup':
                                    px=dc[i]; st=abs(ext-px)+buf; tg=st*(1 if tgt=='1R' else 2) if tgt!='leg' else abs(px-(pl if dr<0 else ph))
                                    if tg<=0: continue
                                    T.append((i+0,nt-1,dr,px,st,tg,0))   # enter at the sweep day's close
                                else:
                                    # need a daily FVG within next 3 days: bar k-2 low > bar k high (bearish)
                                    scale=1.0; found=False
                                    for k in range(i+2,min(i+5,nd-1)):
                                        fac=np.prod(r[i+1:k+1])  # bring day i into day k scale
                                        h2=dh[k-2]*np.prod(r[k-1:k+1]); l2=dl[k-2]*np.prod(r[k-1:k+1])
                                        fvg=(l2>dh[k]) if dr<0 else (h2<dl[k])
                                        if fvg: found=True; break
                                    if not found: continue
                                    E=ext*np.prod(r[i+1:k+1]); lw=dl[i:k+1].min() if dr<0 else dh[i:k+1].max()
                                    lw=(np.min(dl[i:k+1]*np.cumprod(r[i+1:k+2][::-1])[::-1][:k+1-i]) if dr<0 else np.max(dh[i:k+1]*np.cumprod(r[i+1:k+2][::-1])[::-1][:k+1-i])) if k+1<nd else lw
                                    lvl=lw+f*(E-lw)
                                    # limit order from day k+1 for up to 5 days
                                    for dd in range(k+1,min(k+6,nd-1)):
                                        fac=np.prod(r[k+1:dd+1]); lv=lvl*fac; Ed=E*fac
                                        hrow=H[dd]; lrow=L[dd]
                                        if dr<0: jj=np.flatnonzero(hrow>=lv); bad=np.flatnonzero(hrow>Ed)
                                        else: jj=np.flatnonzero(lrow<=lv); bad=np.flatnonzero(lrow<Ed)
                                        if len(bad) and (not len(jj) or bad[0]<jj[0]): break
                                        if len(jj):
                                            j=jj[0]; px=max(lv,O[dd,j]) if dr<0 else min(lv,O[dd,j]); st=abs(Ed+(-dr)*buf-px)
                                            tg=st*(1 if tgt=='1R' else 2) if tgt!='leg' else abs(px-lw*fac)
                                            if tg>0 and st>0: T.append((dd,j,dr,px,st,tg,1))
                                            break
                        if len(T)<30: continue
                        T=np.array(T)
                        pnl,hold=simx(H,L,C,O,T[:,0].astype(np.int64),T[:,1].astype(np.int64),T[:,2].astype(np.int64),T[:,3],T[:,4],T[:,5],maxd,cst,T[:,6].astype(np.int64))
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

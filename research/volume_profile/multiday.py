# Multi-day big-target version: enter at the session's last minute on day d (filters known by then incl. today's bar),
# bracket stop/target in ATR, hold up to N sessions; gaps through a level fill at the next session open.
import numpy as np, pandas as pd, numba as nb, sys, core, search
@nb.njit(cache=True)
def simm(H,L,C,O,d0,dirn,stop,tgt,maxd,cost,scl):
    nd=H.shape[0]; nt=H.shape[1]; n=len(d0); pnl=np.zeros(n); hold=np.zeros(n)
    for i in range(n):
        px=C[d0[i],nt-1]; s=px-dirn[i]*stop[i]; t=px+dirn[i]*tgt[i]; done=False
        for d in range(d0[i]+1,min(nd,d0[i]+1+maxd)):
            f=scl[d0[i]]/scl[d]   # bring day d prices into the entry day's scale
            o=O[d,0]*f
            if dirn[i]*(o-s)<=0: pnl[i]=dirn[i]*(o-px); done=True; hold[i]=d-d0[i]; break
            if dirn[i]*(o-t)>=0: pnl[i]=dirn[i]*(o-px); done=True; hold[i]=d-d0[i]; break
            for j in range(nt):
                if dirn[i]>0:
                    if L[d,j]*f<=s: pnl[i]=s-px; done=True; break
                    if H[d,j]*f>=t: pnl[i]=t-px; done=True; break
                else:
                    if H[d,j]*f>=s: pnl[i]=px-s; done=True; break
                    if L[d,j]*f<=t: pnl[i]=px-t; done=True; break
            if done: hold[i]=d-d0[i]; break
        if not done:
            dl=min(nd-1,d0[i]+maxd); pnl[i]=dirn[i]*(C[dl,nt-1]*scl[d0[i]]/scl[dl]-px); hold[i]=dl-d0[i]
        pnl[i]-=cost
    return pnl,hold
def tfilters(B):
    """filters known at today's close (today's bar is complete)."""
    D=B['D']; f={}
    raw_ibs=((D.c-D.l)/(D.h-D.l)).values
    f['all']=np.ones(len(D),bool); f['up50']=np.r_[D.up50.values[1:],False]; f['dn50']=~f['up50']
    f['up200']=np.r_[D.up200.values[1:],False]; f['dn200']=~f['up200']
    f['ibs_lo']=raw_ibs<0.2; f['ibs_hi']=raw_ibs>0.8; f['ibs_mid']=(raw_ibs>=0.2)&(raw_ibs<=0.8)
    v=np.r_[D.vix.values[1:],np.nan]; vc=np.r_[D.vixchg.values[1:],np.nan]; v10=np.r_[D.vix10.values[1:],np.nan]
    f['vix_lo']=v<15; f['vix_mid']=(v>=15)&(v<20); f['vix_hi']=v>=20; f['vix_up']=vc>0.05; f['vix_dn']=vc<-0.05; f['vix_spk']=v10>1.15
    for i,n in enumerate(['mon','tue','wed','thu','fri']): f[n]=D.dow.values==i
    f['pre_fomc']=np.r_[D.pre_fomc.values[1:],False]; f['fomc']=D.fomc.values; f['me']=D.me.values
    f['close_above_va']=D.c.values>D.vah.values; f['close_below_va']=D.c.values<D.val.values
    f['close_above_pvah']=D.c.values>D.pvah.values; f['close_below_pval']=D.c.values<D.pval.values
    f['vbh']=D.poc.values>D.pvah.values; f['vbl']=D.poc.values<D.pval.values
    f['nr']=(D.rng.values<0.6*D.atr.values); f['wide']=(D.rng.values>1.5*D.atr.values)
    r1=(D.c/D.pc-1).values; f['down_day']=r1<0; f['up_day']=r1>0; f['big_down']=r1<-0.01; f['big_up']=r1>0.01
    lo10=D.l.rolling(10).min().values; hi10=D.h.rolling(10).max().values
    f['low10']=D.l.values<=lo10; f['high10']=D.h.values>=hi10
    names=list(f); return names,np.column_stack([np.nan_to_num(np.asarray(f[x],float)) for x in names]).astype(bool)
GR=[(s,r,h) for s in (0.5,1.0,1.5,2.0) for r in (1.0,1.5,2.0) for h in (1,3,5,10)]
def run(p,minn=40):
    B=core.build(p); D=B['D']; names,F=tfilters(B); yr=D.index.year.values; cst=sum(core.COST[p][:2])
    ok=np.flatnonzero(np.isfinite(D.atr.values)&(np.arange(len(D))<len(D)-1)); res=[]
    atr_t=np.r_[D.atr.values[1:],np.nan]   # ATR incl. today known at today's close
    for dr in (1,-1):
        for s,r,h in GR:
            d0=ok; sv=atr_t[d0]*s; tv=sv*r
            pnl,hold=simm(B['H'],B['L'],B['C'],B['O'],d0.astype(np.int64),np.full(len(d0),dr,np.int64),sv,tv,h,cst,B['scl'])
            w=(pnl>0).astype(float); Fd=F[d0].astype(float); y=yr[d0]; keep={}
            for per,m in (('pre',y<2024),('post',y>=2024),('a',y<2020),('b',y>=2020)):
                Fm=Fd*m[:,None]; keep[per]=(Fm.T@Fd,Fm.T@(Fd*w[:,None]),Fm.T@(Fd*pnl[:,None]))
            iu=np.triu_indices(len(names))
            for i,j in zip(*iu):
                N={k:v[0][i,j] for k,v in keep.items()}
                if N['pre']<minn or N['post']<8: continue
                row=[p,dr,s,r,h,names[i],names[j]]
                for per in ('pre','post','a','b'):
                    n_,w_,p_=keep[per][0][i,j],keep[per][1][i,j],keep[per][2][i,j]; row+= [int(n_),w_/max(n_,1),p_/max(n_,1)]
                res.append(row)
    R=pd.DataFrame(res,columns=['mkt','dir','stop_atr','R','maxdays','f1','f2','n_pre','wr_pre','avg_pre','n_post','wr_post','avg_post','n_a','wr_a','avg_a','n_b','wr_b','avg_b'])
    R.to_pickle(f'resm_{p}.pkl'); return R
if __name__=='__main__':
    for p in sys.argv[1:]:
        R=run(p); R['wr_min']=R[['wr_pre','wr_post','wr_a','wr_b']].min(axis=1); print(p,len(R)); print(R.sort_values('wr_min',ascending=False).head(10).round(2).to_string(),flush=True)

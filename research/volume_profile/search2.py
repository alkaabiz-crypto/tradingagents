import numpy as np, pandas as pd, sys, core, setups, itertools, pickle
from entfeat import efeat
def filters(B,E=None):
    D=B['D']; f={}
    f['all']=np.ones(len(D),bool)
    f['up50']=D.up50.values; f['dn50']=~D.up50.values; f['up200']=D.up200.values; f['dn200']=~D.up200.values
    f['ibs_lo']=D.ibs_p.values<0.25; f['ibs_hi']=D.ibs_p.values>0.75; f['ibs_mid']=(D.ibs_p.values>=0.25)&(D.ibs_p.values<=0.75)
    f['vix_lo']=D.vix.values<15; f['vix_mid']=(D.vix.values>=15)&(D.vix.values<20); f['vix_hi']=D.vix.values>=20; f['vix_vhi']=D.vix.values>=25
    f['vix_up']=D.vixchg.values>0.05; f['vix_dn']=D.vixchg.values<-0.05; f['vix_spk']=D.vix10.values>1.15
    for i,n in enumerate(['mon','tue','wed','thu','fri']): f[n]=D.dow.values==i
    f['fomc']=D.fomc.values; f['pre_fomc']=D.pre_fomc.values; f['post_fomc']=D.post_fomc.values; f['no_fomc']=~(D.fomc.values|D.pre_fomc.values)
    f['me']=D.me.values
    o=D.o.values; f['open_above_va']=o>D.pvah.values; f['open_in_va']=(o<=D.pvah.values)&(o>=D.pval.values); f['open_below_va']=o<D.pval.values
    f['open_above_ph']=o>D.ph.values; f['open_below_pl']=o<D.pl.values
    f['gap_up']=D.gap.values>0.1; f['gap_dn']=D.gap.values<-0.1; f['gap_flat']=np.abs(D.gap.values)<=0.1
    f['nr7']=D.nr7.values; f['wide_p']=D.wide_p.values
    f['ret_up']=D.ret_p.values>0; f['ret_dn']=D.ret_p.values<0; f['r5_up']=D.ret5.values>0.01; f['r5_dn']=D.ret5.values<-0.01
    f['pclose_above_pvah']=D.pc.values>D.pvah.values; f['pclose_below_pval']=D.pc.values<D.pval.values
    f['pva_narrow']=((D.pvah-D.pval)/D.atr).values<0.4; f['pva_wide']=((D.pvah-D.pval)/D.atr).values>0.6
    names=list(f); F=np.column_stack([np.nan_to_num(np.asarray(f[n],float)) for n in names]).astype(bool)
    return names,F
GRID=[(s,r) for s in (0.1,0.15,0.2,0.3,0.5,0.75) for r in (1.0,1.5,2.0)]
def run(p, minn=40, out=None, tag=''):
    B=core.build(p); E=setups.gen(B); D=B['D']; cst=sum(core.COST[p][:2])
    names,F=filters(B); yr=D.index.year.values
    res=[]; keep={}
    H,L,C=B['H'],B['L'],B['C']; kend=B['nt']-1
    atr=D.atr.values
    for (st,dr),g in E.groupby(['setup','dir']):
        en,G=efeat(B,g); allnames=names+en
        d=g.d.values; k=g.k.values.astype(np.int64); px=g.px.values.astype(np.float64); dn=np.full(len(g),dr,np.int64)
        grid=[(f'{s}atr',f'{r}R',atr[d]*s,atr[d]*s*r) for s,r in GRID]
        if p=='SPXUSD': grid.append(('reel11.75','18pt',np.full(len(d),11.75),np.full(len(d),18.0)))
        if p=='NSXUSD': grid.append(('reel40','60pt',np.full(len(d),40.0),np.full(len(d),60.0)))
        for sn,rn,sv,tv in grid:
            pnl,o,kx=core.sim(H,L,C,d.astype(np.int64),k,dn,px,sv.astype(np.float64),tv.astype(np.float64),kend,cst,g.ib.values.astype(np.int64))
            w=(pnl>0).astype(float); Fd=np.hstack([F[d],G]).astype(float); y=yr[d]
            for per,m in (('pre',y<2024),('post',y>=2024),('a',y<2020),('b',y>=2020)):
                Fm=Fd*m[:,None]
                N=Fm.T@Fd; W=Fm.T@(Fd*w[:,None]); P=Fm.T@(Fd*pnl[:,None])
                keep[per]=(N,W,P)
            Npre,Wpre,Ppre=keep['pre']; Npo,Wpo,Ppo=keep['post']; Na,Wa,Pa=keep['a']; Nb,Wb,Pb=keep['b']
            iu=np.triu_indices(len(allnames))
            for i,j in zip(*iu):
                if Npre[i,j]<minn or Npo[i,j]<8: continue
                wp=Wpre[i,j]/Npre[i,j]
                if wp<0.6 and Ppre[i,j]<=0: continue
                res.append((p,st,dr,sn,rn,allnames[i],allnames[j],int(Npre[i,j]),wp,Ppre[i,j]/Npre[i,j],int(Npo[i,j]),Wpo[i,j]/Npo[i,j],Ppo[i,j]/Npo[i,j],
                            int(Na[i,j]),Wa[i,j]/max(Na[i,j],1),Pa[i,j]/max(Na[i,j],1),int(Nb[i,j]),Wb[i,j]/max(Nb[i,j],1),Pb[i,j]/max(Nb[i,j],1),np.nanmean(sv)))
    R=pd.DataFrame(res,columns=['mkt','setup','dir','stop','tgt','f1','f2','n_pre','wr_pre','avg_pre','n_post','wr_post','avg_post','n_a','wr_a','avg_a','n_b','wr_b','avg_b','stop_pts'])
    R.to_pickle(out or f'/home/user/hd/vp/res{tag}_{p}.pkl'); return R
if __name__=='__main__':
    for p in sys.argv[1:]:
        R=run(p,tag='2'); print(p,len(R),flush=True)
        q=R[(R.wr_pre>=0.8)&(R.wr_post>=0.8)].sort_values('wr_pre',ascending=False)
        print(q.head(30).to_string())

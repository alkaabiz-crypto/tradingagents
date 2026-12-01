# News-timed big-bracket trades: CPI/NFP (8:30 NY) and FOMC (14:00 NY). Enter after the release in the direction of the
# first move (continuation) or against it (fade); brackets in ATR; exit by 16:00 NY.
import numpy as np, pandas as pd, sys, core
sys.path.insert(0,'/home/user/hd'); import events
core.WIN['idx']=(480,960)
res=[]
for p in ['SPXUSD','NSXUSD','XAUUSD','EURUSD','GBPUSD','USDJPY','BCOUSD','GBPJPY']:
    B=core.build(p); D=B['D']; a=B['a']; H,L,C=B['H'],B['L'],B['C']; cst=sum(core.COST[p][:2])
    ref=core.build.__globals__  # noqa
    import hdload
    M=np.load('/home/user/hd/new/m_EURUSD.npz')
    ev={}
    ev['cpi']=events.spike_days(M,10,15,[0,1,2,3,4]); ev['nfp']=events.spike_days(M,1,7,[4]); ev['fomc']=events.fomc()
    for name,lst in ev.items():
        days=pd.DatetimeIndex([pd.Timestamp(t).tz_localize('UTC').tz_convert('America/New_York').tz_localize(None).normalize() for t in lst])
        di=np.flatnonzero(D.index.isin(days)); rel=(510 if name!='fomc' else 840)-a
        for wait in (5,15,30,60):
            k0=rel+wait-1
            if k0>=B['nt']-30: continue
            first=np.sign(C[di,k0]-C[di,rel-1])
            for mode,sg in (('cont',1),('fade',-1)):
                dr=(first*sg).astype(np.int64); ok=dr!=0
                for s in (0.15,0.25,0.4,0.6):
                    for r in (1.0,1.5,2.0):
                        atr=D.atr.values[di[ok]]; px=C[di[ok],k0].astype(float)
                        pnl,o,kx=core.sim(H,L,C,di[ok].astype(np.int64),np.full(ok.sum(),k0,np.int64),dr[ok],px,atr*s,atr*s*r,B['nt']-1,cst,np.zeros(ok.sum(),np.int64))
                        yr=D.index.year.values[di[ok]]
                        def wr(m): return (pnl[m]>0).mean() if m.sum() else np.nan
                        res.append((p,name,wait,mode,s,r,ok.sum(),wr(yr>0),wr(yr<2024),wr(yr>=2024),wr(yr<2020),wr(yr>=2020),pnl.mean(),pnl[yr<2024].mean(),pnl[yr>=2024].mean()))
    print(p,flush=True)
R=pd.DataFrame(res,columns=['mkt','event','wait_min','mode','stop_atr','R','n','wr','wr_pre','wr_post','wr_a','wr_b','avg','avg_pre','avg_post'])
R.to_pickle('evbr.pkl'); R['wr_min']=R[['wr_pre','wr_post','wr_a','wr_b']].min(axis=1)
pd.set_option('display.width',250); print(R.sort_values('wr_min',ascending=False).head(25).round(2).to_string())

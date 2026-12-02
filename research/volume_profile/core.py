# Volume-profile / big-target intraday test engine (tradingagents). Data: histdata 1-min, DST-fixed (hdload.stamps_to_utc).
# No real volume in histdata -> profile = time-at-price (TPO) per 1-min bar (each bar adds 1 to every bin it spans).
import numpy as np, pandas as pd, numba as nb, sys
sys.path.insert(0,'/home/user/hd'); sys.path.insert(0,'/home/user/hd/new')
from lib2 import FOMC
# (spread pts, slippage pts, $ per point per 1 lot, min lot)  -- Exness Standard swap-free
COST={'SPXUSD':(0.40,0.10,1.0,0.14),'NSXUSD':(1.12,0.30,1.0,0.05),'XAUUSD':(0.20,0.05,100.0,0.01),'BCOUSD':(0.04,0.01,1000.0,0.01),
      'EURUSD':(0.00012,0.00002,100000.0,0.01),'GBPUSD':(0.00015,0.00002,100000.0,0.01),'USDJPY':(0.014,0.002,1000.0/150,0.01),'GBPJPY':(0.025,0.004,1000.0/150,0.01),'BTC':(6.40,2.0,1.0,0.01)}
NAME={'SPXUSD':'US500','NSXUSD':'USTEC','XAUUSD':'Gold','BCOUSD':'UKOIL','EURUSD':'EURUSD','GBPUSD':'GBPUSD','USDJPY':'USDJPY','GBPJPY':'GBPJPY','BTC':'BTCUSD'}
WIN={'idx':(570,960),'fx':(180,1020)}   # NY minutes: indices RTH 9:30-16:00; others London open 3:00 -> 17:00 NY
def kind(p): return 'idx' if p in ('SPXUSD','NSXUSD') else 'fx'

@nb.njit(cache=True)
def tpo(h,l,b):
    lo=np.nanmin(l); hi=np.nanmax(h)
    if not np.isfinite(lo): return np.nan,np.nan,np.nan
    i0=int(np.floor(lo/b)); n=int(np.floor(hi/b))-i0+1
    cnt=np.zeros(n)
    for j in range(len(h)):
        if np.isfinite(h[j]):
            a=int(np.floor(l[j]/b))-i0; z=int(np.floor(h[j]/b))-i0
            for q in range(a,z+1): cnt[q]+=1
    poc=np.argmax(cnt); tot=cnt.sum(); s=cnt[poc]; a=poc; z=poc
    while s<0.7*tot:
        up=cnt[z+1] if z+1<n else -1.0; dn=cnt[a-1] if a-1>=0 else -1.0
        if up>=dn: z+=1; s+=up
        else: a-=1; s+=dn
    return (i0+poc+0.5)*b,(i0+z+1)*b,(i0+a)*b   # poc, vah, val

def build(p):
    X=pd.read_pickle(f'/home/user/hd/vp/{p}.pkl')
    ny=X.index.tz_localize('UTC').tz_convert('America/New_York')
    m=(ny.hour*60+ny.minute).values; d=ny.tz_localize(None).normalize()
    a,b=WIN[kind(p)]; keep=(m>=a)&(m<b)&(ny.dayofweek<5)
    X=X[keep]; m=m[keep]; d=d[keep]
    days=np.unique(d.values); di=np.searchsorted(days,d.values); nt=b-a
    H=np.full((len(days),nt),np.nan,np.float32); L=H.copy(); C=H.copy(); O=H.copy()
    H[di,m-a]=X.h.values; L[di,m-a]=X.l.values; C[di,m-a]=X.c.values; O[di,m-a]=X.o.values
    cnt=np.isfinite(C).sum(1); ok=cnt>0.8*nt
    days,H,L,C,O=days[ok],H[ok],L[ok],C[ok],O[ok]
    # forward fill missing minutes
    for M in (C,):
        dfc=pd.DataFrame(M.T).ffill().bfill().values.T; M[:]=dfc
    miss=~np.isfinite(H); H[miss]=C[miss]; L[miss]=C[miss]; O[miss]=C[miss]
    scl=(C[-1,-1]/C[:,-1]).astype(np.float32)   # price-level scaling to today's level
    H*=scl[:,None]; L*=scl[:,None]; C*=scl[:,None]; O*=scl[:,None]
    D=pd.DataFrame(index=pd.DatetimeIndex(days)); D['o']=O[:,0]; D['h']=H.max(1); D['l']=L.min(1); D['c']=C[:,-1]
    bsz=C[-1,-1]*0.0002
    pr=np.array([tpo(H[i],L[i],bsz) for i in range(len(days))])
    D['poc'],D['vah'],D['val']=pr[:,0],pr[:,1],pr[:,2]
    # previous-day values are all in units of the previous day's scale; rescale so they compare with today's prices
    r=np.r_[np.nan,scl[1:]/scl[:-1]]
    for k in ['h','l','c','poc','vah','val']: D['p'+k]=D[k].shift(1)*r
    D['rng']=(D.h-D.l); D['atr']=D.rng.rolling(14).mean().shift(1)*r
    D['ibs_p']=((D.c-D.l)/(D.h-D.l)).shift(1)
    lc=np.log(D.c); D['sma50']=(lc.diff().fillna(0).shift(1)) # placeholder
    # trend on unscaled closes: use scaled close ratios (scale cancels within a day only) -> use raw closes
    raw=D.c/scl; D['up50']=(raw.shift(1)>raw.rolling(50).mean().shift(1)); D['up200']=(raw.shift(1)>raw.rolling(200).mean().shift(1))
    D['ret_p']=raw.pct_change().shift(1); D['ret5']=(raw.shift(1)/raw.shift(6)-1)
    D['gap']=(D.o-D.pc)/D.atr
    D['nr7']=(D.rng==D.rng.rolling(7).min()).shift(1).fillna(False).astype(bool)
    D['wide_p']=(D.rng.shift(1)*r>1.5*D.atr)
    D['dow']=D.index.dayofweek
    v=pd.read_pickle('/home/user/hd/vp/vix.pkl').close; v.index=v.index.normalize(); v=v[~v.index.duplicated()]
    vp=v.reindex(D.index,method='ffill').shift(1)   # VIX close known before today's session
    D['vix']=vp; D['vixchg']=vp/vp.shift(1)-1; D['vix10']=vp/v.reindex(D.index,method='ffill').shift(2).rolling(10).mean()
    fom=pd.DatetimeIndex([x for x in FOMC if x not in ('2020-03-03','2020-03-15')])
    D['fomc']=D.index.isin(fom); D['pre_fomc']=D.index.isin(fom-pd.Timedelta(days=1))|D.index.isin(fom-pd.Timedelta(days=3))&(fom-pd.Timedelta(days=3)).dayofweek.isin([4]).any()
    D['pre_fomc']=pd.Series(D.index,index=D.index).apply(lambda t: any(0<(f-t).days<=2 for f in fom[(fom>t-pd.Timedelta(days=5))&(fom<t+pd.Timedelta(days=5))]))
    D['post_fomc']=pd.Series(D.index,index=D.index).apply(lambda t: any(0<(t-f).days<=1 for f in fom[(fom>t-pd.Timedelta(days=5))&(fom<t+pd.Timedelta(days=5))]))
    D['me']=(D.index.to_period('M')!=pd.DatetimeIndex(np.r_[D.index[1:],D.index[-1:]+pd.Timedelta(days=1)]).to_period('M'))
    return dict(p=p,days=D.index,H=H,L=L,C=C,O=O,D=D,a=a,nt=H.shape[1],scl=scl.astype(np.float64))

@nb.njit(cache=True)
def sim(H,L,C,dayi,k,dirn,px,stop,tgt,kend,cost,ib):
    n=len(dayi); pnl=np.zeros(n); out=np.zeros(n,np.int8); kx=np.zeros(n,np.int32)
    for i in range(n):
        d=dayi[i]; s=px[i]-dirn[i]*stop[i]; t=px[i]+dirn[i]*tgt[i]; res=0; ex=np.nan
        if ib[i]==1:   # filled inside bar k at a level: the rest of that bar may hit the stop (count it), never the target
            if (dirn[i]>0 and L[d,k[i]]<=s) or (dirn[i]<0 and H[d,k[i]]>=s):
                pnl[i]=-stop[i]-cost; out[i]=-1; kx[i]=k[i]; continue
        for j in range(k[i]+1,kend+1):
            if dirn[i]>0:
                if L[d,j]<=s: res=-1; ex=s; break
                if H[d,j]>=t: res=1; ex=t; break
            else:
                if H[d,j]>=s: res=-1; ex=s; break
                if L[d,j]<=t: res=1; ex=t; break
        if res==0: ex=C[d,kend]; j=kend
        pnl[i]=dirn[i]*(ex-px[i])-cost; out[i]=res; kx[i]=j
    return pnl,out,kx

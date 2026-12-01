# Daily-bar replay of the tradingagents signal-led DCA bots through the SAME basket engine (eng2.run2).
# Each day becomes 4 sub-bars: open->first extreme->second extreme->close (up day: O-L-H-C, down day: O-H-L-C), then a
# "decision" sub-bar at the close where a new signal can open a basket (signal known at the close, entry ~ close price).
# Same signals, filters, steps, lots, TP/stop, exits as dca_paper.py BOTS (unchanged). $ sized at today's price level (scl).
import sys, numpy as np, pandas as pd
sys.path.insert(0,'/home/user/hd/new'); from eng2 import run2
sys.path.insert(0,'/home/user/hd/oos'); from eng2v import run2v
sys.path.insert(0,'/mnt/project-files/tradingagents-lab/dca_paper')
B6={'U':dict(sig='wr',n=5,thr=90,filt='calm',dirm='long',win='day',step=0.6,stepm=1.0,ne=1,lots=[0.05,0.10],tp=0.3,stop=1.5,exit='none',addm=1,spread=1.12,slip=0.30,mkt='NDX'),
    'I':dict(sig='ibs',dirm='long',win='once',step=0.25,stepm=1.5,ne=2,lots=[0.14,0.14,0.14],tp=0.5,stop=0.0,exit='sigoff',addm=0,spread=0.40,slip=0.10,mkt='SPX'),
    'T':dict(sig='ibs10',dirm='long',win='day',step=0.4,stepm=1.0,ne=1,lots=[0.14,0.28],tp=0.5,stop=3.0,exit='5day',addm=1,spread=0.40,slip=0.10,mkt='SPX'),
    'W':dict(sig='turn_tue',dirm='long',win='day',step=0.6,stepm=1.0,ne=1,lots=[0.14,0.28],tp=0.5,stop=3.0,exit='5day',addm=1,spread=0.40,slip=0.10,mkt='SPX'),
    'D':dict(sig='dip2',filt='calm',dirm='long',win='once',step=0.4,stepm=1.5,ne=1,lots=[0.14,0.28],tp=0.5,stop=3.0,exit='sigoff',addm=1,spread=0.40,slip=0.10,mkt='SPX'),
    'V':dict(sig='vix_rev',dirm='long',win='once',step=0.10,stepm=1.5,ne=2,lots=[0.05,0.05,0.05],tp=0.15,stop=3.0,exit='sigoff',addm=1,spread=1.12,slip=0.30,mkt='NDX')}
def rsi(c,n):
    d=c.diff(); up=d.clip(lower=0).ewm(alpha=1/n,adjust=False).mean(); dn=(-d.clip(upper=0)).ewm(alpha=1/n,adjust=False).mean(); return 100-100/(1+up/dn)
def signal(name,D,up,dn,b,vix):
    o,h,l,c=D.Open,D.High,D.Low,D.Close
    if name=='pre': return b['sigarr']   # precomputed long signal (1/0), aligned to D
    if name=='wr':
        n,thr=b['n'],b['thr']; wr=((h.rolling(n).max()-c)/(h.rolling(n).max()-l.rolling(n).min()).replace(0,np.nan)*-100).values
        return np.where((wr<-thr)&up,1,np.where((wr>-(100-thr))&dn,-1,0))
    ibs=((c-l)/(h-l).replace(0,np.nan)).values
    if name=='ibs': return np.where((ibs<0.2)&up,1,np.where((ibs>0.8)&dn,-1,0))
    if name=='ibs10': return np.where((ibs<0.1)&up,1,np.where((ibs>0.9)&dn,-1,0))
    if name=='turn_tue': return np.where((D.index.dayofweek==0)&(c<c.shift()).values&up,1,0)
    if name=='low5': return np.where((c<=l.rolling(5).min().shift()).values&up,1,np.where((c>=h.rolling(5).max().shift()).values&dn,-1,0))
    if name=='down3':
        a=(c<c.shift()); bb=(c>c.shift()); d3=(a&a.shift(fill_value=False)&a.shift(2,fill_value=False)).values; u3=(bb&bb.shift(fill_value=False)&bb.shift(2,fill_value=False)).values
        return np.where(d3&up,1,np.where(u3&dn,-1,0))
    if name=='dip2':
        parts=[signal(k,D,up,dn,dict(n=2,thr=80),vix) for k in ('wr','ibs','ibs10','low5','down3','turn_tue')]
        r2=rsi(c,2); parts.append(np.where((r2<10).values&up,1,0))
        r3=((r2<r2.shift())&(r2.shift()<r2.shift(2))&(r2.shift(2)<60)&(r2<10)).values; parts.append(np.where(r3&up,1,0))
        return np.where(sum(np.clip(p,0,1) for p in parts)>=2,1,0)
    if name=='vix_rev':
        v=vix; rev=((v/v.rolling(10).mean()).shift()>1.15)&(v.pct_change()<-0.05)
        pos=np.searchsorted(v.index.values,D.index.values,side='left')-1
        r=np.where(pos>=0,rev.values[np.clip(pos,0,None)],False); return np.where(r&up,1,0)
    raise ValueError(name)
def replay(D,b,vix,lotmult=1.0,start=None,end=None,cs=1.0,path='natural',guard=None):
    D=D.rename(columns={'open':'Open','high':'High','low':'Low','close':'Close'})
    o,h,l,c=D.Open,D.High,D.Low,D.Close
    s200=c.rolling(200).mean(); up=(c>s200).values; dn=(c<s200).values
    sig=signal(b['sig'],D,up,dn,b,vix)
    if b.get('filt')=='calm':
        a14=pd.concat([h-l,(h-c.shift()).abs(),(l-c.shift()).abs()],axis=1).max(axis=1).rolling(14).mean()
        cp=(a14/c).rolling(252,min_periods=60).rank(pct=True); sig=np.where((cp<0.7).values,sig,0)
    if b['dirm']=='long': sig=np.where(sig>0,sig,0)
    if b.get('placebo') is not None:   # random days, same count, only on up-trend days (keeps the 200-day filter)
        rng=np.random.default_rng(b['placebo']); k=int((sig>0).sum()); pool=np.where(up)[0]
        sig=np.zeros(len(sig)); sig[rng.choice(pool,min(k,len(pool)),replace=False)]=1
    g=guard or {}
    vp=vix.reindex(D.index,method='ffill').shift(1).values   # VIX close known before the day's decision
    vpd=vix.reindex(D.index,method='ffill').values           # VIX close of the decision day (decision at 15:56 NY ~ VIX near close)
    blockday=np.zeros(len(D),bool)
    if g.get('vixcap'): sig=np.where(np.nan_to_num(vp)>=g['vixcap'],0,sig)
    if g.get('slope'): sl=s200-s200.shift(20); sig=np.where((sl<0).values,0,sig)
    if g.get('noadd_vix'): blockday=np.nan_to_num(vp)>=g['noadd_vix']
    # Dec 1 crash early-warning: g['warn'] = bool Series (already lagged: True on day d only if known before day d's decision)
    W=np.zeros(len(D),bool)
    if g.get('warn') is not None: W|=g['warn'].reindex(D.index,method='ffill').fillna(False).values.astype(bool)
    if g.get('dc'): W|=np.r_[False,(c.rolling(50).mean()<s200).values[:-1]]                    # death cross, known yesterday
    if g.get('dd'): W|=np.r_[False,(c/c.rolling(252,min_periods=20).max()-1<-g['dd']).values[:-1]]  # drawdown from 1-yr high
    if W.any():
        sig=np.where(W,0,sig); blockday=blockday|W
    tr=pd.concat([h-l,(h-c.shift()).abs(),(l-c.shift()).abs()],axis=1).max(axis=1).rolling(14).mean().fillna(0).values
    exL=(c>h.shift()).values; trend=np.where(up,1.0,np.where(dn,-1.0,0.0))
    n=len(D); O=o.values; H=h.values; L=l.values; C=c.values
    # sub-bars: per day 3 path bars + 1 decision bar
    po=np.zeros(4*n); ph=np.zeros(4*n); pl=np.zeros(4*n); pc=np.zeros(4*n)
    upday=C>=O if path=='natural' else (np.ones(n,bool) if path=='low_first' else np.zeros(n,bool))
    x1=np.where(upday,L,H); x2=np.where(upday,H,L)
    seq=[(O,x1),(x1,x2),(x2,C),(C,C)]
    for j,(a,z) in enumerate(seq):
        po[j::4]=a; pc[j::4]=z; ph[j::4]=np.maximum(a,z); pl[j::4]=np.minimum(a,z)
    dayi=np.repeat(np.arange(n),4); isdec=np.tile([False,False,False,True],n)
    # decision bar of day d carries day d's signal; 'day' window keeps it allowed through the next day's path bars
    s=np.zeros(4*n); allow=np.zeros(4*n,bool)
    s[isdec]=sig; allow[isdec]=True
    if b['win']=='day':
        nxt=np.r_[0,sig[:-1]]
        for j in range(3): s[j::4]=nxt; allow[j::4]=True
        allow[0:3]=False
    atr=np.zeros(4*n); atr[isdec]=tr
    for j in range(3): atr[j::4]=np.r_[0,tr[:-1]]
    addok=np.zeros(4*n); addok[isdec]=trend
    for j in range(3): addok[j::4]=np.r_[0,trend[:-1]]
    z=np.zeros(4*n,np.bool_)
    nbk=np.repeat(blockday,4)
    eL=z.copy()
    if b['exit']=='sigoff': eL[isdec]=exL
    mh={'5day':20}.get(b['exit'],0)
    scl=np.repeat(C[-1]/C,4)   # today's price level
    a=0 if start is None else int(np.searchsorted(D.index.values,np.datetime64(start)))*4
    e=4*n if end is None else int(np.searchsorted(D.index.values,np.datetime64(end)))*4
    Lt=np.zeros(12); Lt[:len(b['lots'])]=np.array(b['lots'])*lotmult
    spread=b['spread']*b.get('spmult',1.0)/scl; slip=b['slip']*b.get('spmult',1.0)/scl   # Exness cost scaled to each day's price level
    rec=np.zeros((20000,4))
    nx=z.copy()
    if g.get('exit') and W.any(): nx[0::4]=W   # close any open basket at the open of a warning day
    r=run2v(po,ph,pl,pc,s.astype(float),allow,addok,eL,z,atr,a,e,b['step'],b['stepm'],Lt,b['ne'],b['tp'],b['stop'],mh,cs,spread,slip,100000.0,rec,scl,b.get('addm',1),0.0,0.0,0.0,nbk,nx)
    R=pd.DataFrame(rec[:r[6]],columns=['i0','i1','pnl','k']); R['date']=D.index.values[(R.i1.astype(int)//4)]
    return r,R

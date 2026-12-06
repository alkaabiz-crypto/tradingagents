# Noise-band one-trade-a-day rule (nickafischer reel, Concretum-style) on US500/USTEC CFDs, histdata 1-min, Exness costs.
import pandas as pd, numpy as np, sys, json
MK={'US500':dict(p='SPXUSD',lot=0.14,cost=0.6),'USTEC':dict(p='NSXUSD',lot=0.05,cost=2.0)}
SIG=np.arange(29,270,10)   # closes at 10:00,10:10,...,14:00 NY (bar index 0 = 9:30)
EXIT=375                    # 15:45 NY open
def load(mk):
    p=MK[mk]['p']; M=pd.read_parquet(f'/home/user/st/data/m_{p}.parquet')
    M=M.set_axis(M.index.tz_localize('UTC').tz_convert('America/New_York').tz_localize(None))
    mod=M.index.hour*60+M.index.minute-570; M=M[(mod>=0)&(mod<390)]; mod=M.index.hour*60+M.index.minute-570
    day=M.index.normalize(); days=np.array(sorted(set(day)))
    di=np.searchsorted(days,day); A={}
    for k in 'ohlc':
        a=np.full((len(days),390),np.nan); a[di,mod]=M[k].values; A[k]=a
    cov=np.isfinite(A['c']).mean(1)
    keep=(cov>0.95)&np.isfinite(A['o'][:,0])
    d=pd.DatetimeIndex(days); keep&=~((d>='2023-02-01')&(d<='2023-07-31'))
    for k in 'ohlc': A[k]=pd.DataFrame(A[k][keep]).ffill(axis=1).bfill(axis=1).values
    days=d[keep]; o,h,l,c=A['o'],A['h'],A['l'],A['c']; op=o[:,0]
    mv=np.abs(c/op[:,None]-1); sig=pd.DataFrame(mv).rolling(20).mean().shift(1).values
    dh,dl,dc=h.max(1),l.min(1),c[:,-1]; pc=np.r_[np.nan,dc[:-1]]
    tr=np.maximum(dh-dl,np.maximum(np.abs(dh-pc),np.abs(dl-pc))); atr=pd.Series(tr).rolling(5).mean().shift(1).values.copy()
    vw=np.cumsum((h+l+c)/3,1)/np.arange(1,391)
    orh,orl=h[:,:15].max(1),l[:,:15].min(1)
    return dict(days=days,o=o,h=h,l=l,c=c,op=op,sig=sig,atr=atr,vw=vw,orh=orh,orl=orl,pnow=dc[-1])
def signals(D,band=1.25,orb=0.3,use_vw=True,use_orb=True,use_band=True):
    n=len(D['days']); out=[]
    for i in range(n):
        if not np.isfinite(D['sig'][i,0]) or not np.isfinite(D['atr'][i]): continue
        for t in SIG:
            c=D['c'][i,t]; L=S=True
            if use_orb: L&=c>D['orh'][i]+orb*D['atr'][i]; S&=c<D['orl'][i]-orb*D['atr'][i]
            if use_band: L&=c>D['op'][i]*(1+band*D['sig'][i,t]); S&=c<D['op'][i]*(1-band*D['sig'][i,t])
            if use_vw: L&=c>D['vw'][i,t]; S&=c<D['vw'][i,t]
            if L or S: out.append((i,t,1 if L else -1)); break
    return out
def trade(D,i,t,dr,tp=None,sl=None,trail=None):
    """enter at open of bar t+1; tp/sl in ATR multiples of index pts; exit 15:45. returns gross pts"""
    e=D['o'][i,t+1]; a=D['atr'][i]; best=0
    for k in range(t+1,EXIT):
        hi,lo=D['h'][i,k],D['l'][i,k]
        fav=(hi-e) if dr>0 else (e-lo); adv=(e-lo) if dr>0 else (hi-e)
        if sl is not None and adv>=sl*a: return -sl*a,k
        if tp is not None and fav>=tp*a: return tp*a,k
        if trail is not None:
            if best>=trail*a and (best-((D['c'][i,k]-e)*dr))>=0.5*best: return (D['c'][i,k]-e)*dr,k
            best=max(best,fav)
    return (D['o'][i,EXIT]-e)*dr,EXIT
def run(mk,D,sigs,tp=None,sl=None,trail=None):
    m=MK[mk]; rows=[]
    for i,t,dr in sigs:
        g,k=trade(D,i,t,dr,tp,sl,trail); e=D['o'][i,t+1]; net=g-m['cost']*e/D['pnow']
        rows.append((D['days'][i],dr,t,k,g,net,net*m['lot']*D['pnow']/e))
    return pd.DataFrame(rows,columns=['day','dir','t','k','gross','net','usd'])
def stats(T,lab=''):
    out={}
    for nm,(a,b) in {'2012-23':('2012','2023-12-31'),'2024+':('2024','2027')}.items():
        x=T[(T.day>=a)&(T.day<=b)]
        if len(x)==0: out[nm]=None; continue
        yrs=((pd.Timestamp(b if nm=='2012-23' else '2026-11-13')-pd.Timestamp(a)).days/365.25)
        eq=x.usd.cumsum(); dd=(eq.cummax().clip(lower=0)-eq).max()
        out[nm]=dict(n=len(x),win=round((x.usd>0).mean()*100,1),usd_yr=round(x.usd.sum()/yrs,1),dd=round(dd,1),t=round(x.usd.mean()/x.usd.std()*np.sqrt(len(x)),2) if len(x)>2 else 0,avgw=round(x.usd[x.usd>0].mean(),2),avgl=round(x.usd[x.usd<=0].mean(),2))
    return out

# Dec 1 24h search: daily long-only dip signals using only High/Low/Close (cash-index opens are stale before ~2000)
import numpy as np, pandas as pd
def rsi(c,n):
    d=c.diff(); u=d.clip(lower=0).ewm(alpha=1/n,adjust=False).mean(); w=(-d.clip(upper=0)).ewm(alpha=1/n,adjust=False).mean(); return 100-100/(1+u/w)
def atr(D,n=14):
    h,l,c=D.High,D.Low,D.Close; return pd.concat([h-l,(h-c.shift()).abs(),(l-c.shift()).abs()],axis=1).max(axis=1).rolling(n).mean()
SPECS=[]
for t in (0.1,0.15,0.2,0.25,0.3): SPECS.append(('ibs',t))
for n in (2,3,4):
    for t in (5,10,15,20,25): SPECS.append(('rsi',n,t))
for n in (2,3,5,10):
    for t in (80,90,95): SPECS.append(('wr',n,t))
for n in (2,3,4,5): SPECS.append(('downN',n))
for n in (3,5,10,20): SPECS.append(('lowN',n))
for k in (1.5,2.0,2.5): SPECS.append(('bb',k))
for k in (0.5,1.0,1.5): SPECS.append(('belowma5',k))
for dw in range(5): SPECS.append(('dowdown',dw))
for k in (1.0,1.5,2.0): SPECS.append(('bigdown',k))
for k in (2.0,3.0,4.0): SPECS.append(('drop2d',k))
for t in (0.2,0.3): SPECS.append(('ibs2d',t))     # 2-day avg IBS
for t in (5,10): SPECS.append(('crsi',t))          # ConnorsRSI-like
def raw(spec,D):
    h,l,c=D.High,D.Low,D.Close; k=spec[0]; ibs=(c-l)/(h-l).replace(0,np.nan)
    if k=='ibs': return ibs<spec[1]
    if k=='rsi': return rsi(c,spec[1])<spec[2]
    if k=='wr': n=spec[1]; hh=h.rolling(n).max(); ll=l.rolling(n).min(); return (hh-c)/(hh-ll).replace(0,np.nan)*-100<-spec[2]
    if k=='downN': x=(c<c.shift()).astype(int); return x.rolling(spec[1]).sum()==spec[1]
    if k=='lowN': return c<=l.rolling(spec[1]).min().shift()
    if k=='bb': m=c.rolling(20).mean(); s=c.rolling(20).std(); return c<m-spec[1]*s
    if k=='belowma5': return c<c.rolling(5).mean()-spec[1]*atr(D)
    if k=='dowdown': return pd.Series((D.index.dayofweek==spec[1]),index=D.index)&(c<c.shift())
    if k=='bigdown': return (c.shift()-c)>spec[1]*atr(D).shift()
    if k=='drop2d': return (c.shift(2)-c)/c.shift(2)*100>spec[1]*(atr(D)/c*100).shift()/1.5
    if k=='ibs2d': return ibs.rolling(2).mean()<spec[1]
    if k=='crsi':
        r3=rsi(c,3); st=(c>c.shift()).astype(int)-(c<c.shift()).astype(int)
        run=st.groupby((st!=st.shift()).cumsum()).cumsum(); rs=rsi(run.astype(float),2); pr=(c.pct_change()).rolling(100).rank(pct=True)*100
        return (r3+rs+pr)/3<spec[1]
    raise ValueError(k)
def calm(D):
    a=atr(D); return ((a/D.Close).rolling(252,min_periods=60).rank(pct=True)<0.7)
def make(spec,D,filt):
    c=D.Close; up=c>c.rolling(200).mean(); x=raw(spec,D).fillna(False)&up
    if filt=='calm': x=x&calm(D).fillna(False)
    return x.values.astype(float)

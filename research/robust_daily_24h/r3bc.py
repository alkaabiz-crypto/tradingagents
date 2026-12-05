# Round 49: Plan A crypto legs (BTC NR4 breakout, BTC Williams 0.5 range breakout, ETH above 50-day) frozen, on 10 Binance coins. Per $1k notional, cost 0.1% per trade (+0.1% extra when both sides hit). Placebo: random long/short open-to-close on the same number of days.
import numpy as np, pandas as pd
b=pd.read_pickle('bin_daily.pkl'); C=0.001
def brk(d,kind):
    o,h,l,cl=d.open,d.high,d.low,d.close; rg=h-l
    if kind=='nr4': U,D=h.shift(),l.shift(); ok=(rg<=rg.rolling(4).min()).shift().fillna(False)
    else: U,D=o+0.5*rg.shift(),o-0.5*rg.shift(); ok=pd.Series(True,index=d.index)
    up,dn=(h>=U)&ok,(l<=D)&ok; eL,eS=np.maximum(U,o),np.minimum(D,o)
    r=np.where(up&dn,-(U-D)/o,np.where(up,(cl-eL)/o,np.where(dn,(eS-cl)/o,0.0)))-((up|dn)*C+(up&dn)*C)
    return pd.Series(r*1000,index=d.index).fillna(0),(up|dn)
def trend(d):
    e=d.close; s=(e>e.rolling(50).mean()).astype(float).shift().fillna(0); return (s*e.pct_change().fillna(0)-(s.diff().abs()>0)*C/2)*1000
def era(x):
    o=[]
    for a,z in (('2018','2024'),('2024','2027')):
        q=x[(x.index>=a)&(x.index<z)]; y=max((min(q.index.max(),pd.Timestamp(z))-max(q.index.min(),pd.Timestamp(a))).days/365,0.1) if len(q) else 1
        o.append(q.sum()/y)
    return o
res=[]
for s in b:
    d=b[s].dropna(); 
    if len(d)<400: continue
    n,ho=brk(d,'nr4'); w,hw=brk(d,'w'); t=trend(d)
    rng=np.random.default_rng(1); dirn=rng.choice([-1,1],len(d)); rr=pd.Series(np.where(ho,dirn*(d.close-d.open)/d.open-C,0)*1000,index=d.index)
    res.append([s,len(d)]+[round(v) for v in era(n)+era(w)+era(t)+era(rr)])
R=pd.DataFrame(res,columns=['coin','days','nr4_18_23','nr4_24p','wil_18_23','wil_24p','trend_18_23','trend_24p','randNR4days_18_23','rand_24p']); print(R.to_string(index=False))
for c in R.columns[2:]: print(c,'positive',(R[c]>0).sum(),'/',len(R))

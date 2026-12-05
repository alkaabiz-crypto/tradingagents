# Round 44: gap-down open recovery. Gap = session open < prior decision price - 0.5 ATR, above 200-day; buy 5 min after open, TP 0.2/0.3 ATR, stop 1 ATR, exit at decision time. Per $1k notional; cost = open spread (US500 0.6, USTEC 2.5 pt; others 1.5x MK cost). Random-day placebo.
import numpy as np, pandas as pd, sys
sys.path.insert(0,'/home/user/hd/new'); from prep import CFG
import wmin_grid as G
def sim(p,tp,gap=0.5,pl=None):
    z,_=G.load(p); tz,s0,dec=CFG[p]; TZ={'ny':'America/New_York'}.get(tz,tz)
    lt=pd.to_datetime(z['t'],unit='m').tz_localize('UTC').tz_convert(TZ).tz_localize(None)
    m=(lt.hour*60+lt.minute).values; h0,m0=map(int,s0.split(':')); hd,md=map(int,dec.split(':')); o0=h0*60+m0; dm=hd*60+md
    day=lt.normalize().values; c,h,l,o=z['c'],z['h'],z['l'],z['o']
    dates=pd.to_datetime(z['dates'],unit='D'); dC=pd.Series(z['dC'],index=dates); atr=pd.Series(z['atr_d'],index=dates); up=dC>dC.rolling(200).mean()
    fx,cost=G.MK[p]; cost={'SPXUSD':0.6,'NSXUSD':2.5}.get(p,cost*1.5)
    sess=(m>=o0)&(m<dm); idx=np.where(sess)[0]; dd=day[idx]; starts=np.r_[0,np.where(dd[1:]!=dd[:-1])[0]+1]; ends=np.r_[starts[1:],len(idx)]
    cand=[]
    for a,b in zip(starts,ends):
        I=idx[a:b]; d=pd.Timestamp(dd[a]); k=dates.searchsorted(d)-1
        if k<200 or m[I[0]]!=o0 or len(I)<30: continue
        pc=dC.iloc[k]; A=atr.iloc[k]
        if not up.iloc[k] or not np.isfinite(A): continue
        cand.append((d,I,o[I[0]],pc,A))
    sel=[x for x in cand if x[2]<x[3]-gap*x[4]]
    if pl is not None: rng=np.random.default_rng(pl); sel=[cand[i] for i in sorted(rng.choice(len(cand),len(sel),replace=False))]
    out=[]
    for d,I,op,pc,A in sel:
        e=c[I[4]]; T=e+tp*A; S=e-A; x=c[I[-1]]
        for j in I[5:]:
            if l[j]<=S: x=S; break
            if h[j]>=T: x=T; break
        out.append((d,(x-e-cost)/e*1000))
    return pd.DataFrame(out,columns=['date','pnl'])
def st(lab,R):
    o=[]
    for a,b in (('2012','2020'),('2020','2024'),('2024','2027')):
        q=R[(R.date>=a)&(R.date<b)]; y=(min(pd.Timestamp(b),pd.Timestamp('2026-12-01'))-pd.Timestamp(a)).days/365; cc=q.pnl.cumsum()
        o.append(f'n{len(q)} w{(q.pnl>0).mean() if len(q) else 0:.2f} {q.pnl.sum()/y:+.0f}/yr dd{(cc-cc.cummax()).min() if len(q) else 0:.0f}')
    print(f'{lab:22s}',' | '.join(o),flush=True)
for tp in (0.2,0.3):
    for p in G.MK:
        st(f'{p} tp{tp}',sim(p,tp))
        if p in ('SPXUSD','NSXUSD'):
            for pl in (701,702): st(f'  rand{pl}',sim(p,tp,pl=pl))

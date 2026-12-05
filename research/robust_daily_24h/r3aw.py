# Round 43: IBS<0.1 AND close below prior 5-day low (above 200-day), buy at decision time, TP 0.3/0.5 ATR, stop 3 ATR, max 5 days. Minute CFD (all 8 indices) + placebo; daily 1990-2011 unseen on ^GSPC/^NDX (simple daily sim, cost 0.5/1.42 pt).
import numpy as np, pandas as pd, sigs, wmin_grid as G, intra, wsearch as W
r0=sigs.raw
def raw(spec,D):
    if spec[0]=='ibslow': return r0(('ibs',spec[1]),D)&r0(('lowN',spec[2]),D)
    return r0(spec,D)
sigs.raw=raw
def show(lab,R):
    s=intra.st(R[R.date>='2012'][['date','pnl']]); print(f'{lab:24s}',' | '.join(f'n{x[0]} w{x[1]} {x[2]:+.0f}/yr dd{x[3]:.0f}' for x in s),flush=True)
for tp in (0.3,0.5):
    for p in G.MK:
        show(f'{p} tp{tp} real',G.run((('ibslow',0.1,5),None,tp,3.0,'5day','once'),p))
        if p in ('SPXUSD','NSXUSD'):
            for pl in (601,602): show(f'{p} tp{tp} rand{pl}',G.run((('ibslow',0.1,5),None,tp,3.0,'5day','once'),p,placebo=pl))
# daily 1990-2011
def dsim(sym,tp,cost):
    d=W.d[sym]; D=pd.DataFrame({'High':d.high,'Low':d.low,'Close':d.close}); sg=sigs.make(('ibslow',0.1,5),D,None)
    a=(D.High-D.Low).rolling(14).mean().values; c=D.Close.values; h=D.High.values; l=D.Low.values; out=[]; i=0
    while i<len(c)-6:
        if sg[i] and D.index[i]<pd.Timestamp('2012'):
            e=c[i]; T=e+tp*a[i]; S=e-3*a[i]; x=None
            for j in range(i+1,min(i+6,len(c))):
                if l[j]<=S: x=S; break
                if h[j]>=T: x=T; break
            if x is None: x=c[j]
            out.append((D.index[j],(x-e-cost)/e*1000)); i=j
        i+=1
    R=pd.DataFrame(out,columns=['date','pnl']); q=R[R.date>='1990']; cc=q.pnl.cumsum()
    print(f'daily {sym} tp{tp} 1990-2011: n{len(q)} w{(q.pnl>0).mean():.2f} {q.pnl.sum()/22:+.0f}/yr per $1k dd{(cc-cc.cummax()).min():.0f}',flush=True)
for tp in (0.3,0.5):
    dsim('^GSPC',tp,0.5); dsim('^NDX',tp,1.42)

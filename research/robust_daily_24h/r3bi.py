# Round 58: Mix A US legs only when the index is BELOW its 200-day (frozen TP/stop). Minute CFD 2012-26 + random placebo; daily ^GSPC/^NDX 1990-2011 simple sim.
import numpy as np, pandas as pd, sigs, wmin_grid as G, intra, wsearch as W
def make(spec,D,filt):
    c=D.Close; dn=c<c.rolling(200).mean(); return (sigs.raw(spec,D).fillna(False)&dn).values.astype(float)
sigs.make=make
NOT={'SPXUSD':1027,'NSXUSD':1353}
LEGS=[('SPXUSD',('wr',10,80),0.8,'sigoff','wr10 US500'),('SPXUSD',('downN',3),0.3,'none','down3q US500'),('NSXUSD',('downN',3),0.8,'none','down3 USTEC')]
def rep(lab,T):
    s=intra.st(T[T.date>='2012'][['date','pnl']]); print(f'{lab:26s}',' | '.join(f'n{x[0]} w{x[1]} {x[2]:+.0f}/yr dd{x[3]:.0f}' for x in s),flush=True)
def legs(pl=None):
    out=[]
    for p,spec,tp,ex,lab in LEGS:
        R=G.run((spec,None,tp,3.0,ex,'once'),p,placebo=None); 
        if pl is not None:  # random days among below-200 days
            z,D=G.load(p); c=D.Close; dn=(c<c.rolling(200).mean()).values; sd=sigs.make(spec,D,None); k=int(sd.sum()); rng=np.random.default_rng(pl); s2=np.zeros(len(sd)); s2[rng.choice(np.where(dn)[0],k,replace=False)]=1
            sigs.make=lambda *a,**kw: s2; R=G.run((spec,None,tp,3.0,ex,'once'),p); sigs.make=make
        R['pnl']=R.pnl*NOT[p]/1000; R['leg']=lab; out.append(R)
    return pd.concat(out)
M=legs(); rep('below-200 US legs',M)
for l in M.leg.unique(): rep('  '+l,M[M.leg==l])
for k in range(3): rep(f' random below-200 days {k}',legs(1200+k))
# daily 1990-2011, 3-down TP0.8 / stop 3 ATR / max 10 days below 200-day
for sym,cost,n in (('^GSPC',0.5,1027/5000),('^NDX',1.42,1353/15000)):
    d=W.d[sym]; c=d.close.values; h=d.high.values; l=d.low.values; o=d.open.values; a=(d.high-d.low).rolling(14).mean().values
    dn=(d.close<d.close.rolling(200).mean()).values; s=((d.close<d.close.shift()).rolling(3).sum()==3).values&dn; out=[]; i=200
    while i<len(c)-11:
        if s[i] and d.index[i]<pd.Timestamp('2012'):
            e=c[i]; T=e+0.8*a[i]; S=e-3*a[i]; x=None
            for j in range(i+1,i+11):
                if l[j]<=S: x=min(S,o[j]); break
                if h[j]>=T: x=max(T,o[j]); break
            if x is None: x=c[j]
            out.append((d.index[j],(x-e-cost)/e*1000)); i=j
        i+=1
    R=pd.DataFrame(out,columns=['date','pnl']); cc=R.pnl.cumsum(); print(f'daily {sym} 3-down below-200 1990-2011 per $1k: n{len(R)} w{(R.pnl>0).mean():.2f} {R.pnl.sum()/22:+.0f}/yr dd{(cc-cc.cummax()).min():.0f}')

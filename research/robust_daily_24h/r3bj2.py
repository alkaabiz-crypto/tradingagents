# Round 60b: frozen best two bear-regime variants from r3bj on daily data 1990-2011 (unseen), incl. 2000-02 and 2008; + random below-200 days. Per $1k notional.
import numpy as np, pandas as pd, wsearch as W
def sim(sym,cost,tp,stop,days,pl=None):
    d=W.d[sym]; c=d.close.values; h=d.high.values; l=d.low.values; o=d.open.values; a=(d.high-d.low).rolling(14).mean().values
    dn=(d.close<d.close.rolling(200).mean()).values; s=((d.close<d.close.shift()).rolling(3).sum()==3).values&dn
    m=(d.index<pd.Timestamp('2012'))&(d.index>=pd.Timestamp('1990'))
    if pl is not None: rng=np.random.default_rng(pl); k=int((s&m).sum()); s=np.zeros(len(s),bool); s[rng.choice(np.where(dn&m)[0],k,replace=False)]=True
    out=[];i=200
    while i<len(c)-days-1:
        if s[i] and m[i]:
            e=c[i]; T=e+tp*a[i]; S=e-stop*a[i]; x=None
            for j in range(i+1,i+1+days):
                if o[j]<=S or o[j]>=T: x=o[j]; break
                if l[j]<=S: x=S; break
                if h[j]>=T: x=T; break
            if x is None: x=c[j]
            out.append((d.index[j],(x-e-cost)/e*1000)); i=j
        i+=1
    R=pd.DataFrame(out,columns=['date','pnl']); cc=R.pnl.cumsum()
    yr=lambda a,b: R[(R.date>=a)&(R.date<b)].pnl.sum()
    return f'n{len(R)} w{(R.pnl>0).mean():.2f} {R.pnl.sum()/22:+.1f}/yr dd{(cc-cc.cummax()).min():.0f} | 2000-02 {yr("2000","2003"):+.0f} 2008 {yr("2008","2009"):+.0f}'
for lab,sym,cost,tp,st,dy in (('US500 3-down tp0.3 st3 2d','^GSPC',0.5,0.3,3,2),('USTEC 3-down tp0.3 st1.5 1d','^NDX',1.42,0.3,1.5,1)):
    print(lab,'real',sim(sym,cost,tp,st,dy))
    for k in range(3): print('   rand',sim(sym,cost,tp,st,dy,pl=1400+k))

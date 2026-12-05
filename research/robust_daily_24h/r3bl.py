# Round 60d: gold (GLD daily, scaled per $1k) 3-down dip above its own 200-day, only when US500 (^GSPC) is below its 200-day. TP 0.3/0.8 ATR, stop 3, max 10 days. Cost 0.02% (Exness XAU ~$0.20 spread). + random days same condition.
import numpy as np, pandas as pd, wsearch as W
g=pd.read_pickle('cmd_etf.pkl')['GLD']; g.columns=[c.lower() for c in g.columns]; sp=W.d['^GSPC'].close
us=(sp<sp.rolling(200).mean()).reindex(g.index,method='ffill').fillna(False).values
def sim(tp,pl=None):
    c=g.close.values; h=g.high.values; l=g.low.values; o=g.open.values; a=(g.high-g.low).rolling(14).mean().values
    up=(g.close>g.close.rolling(200).mean()).values; cd=up&us; s=((g.close<g.close.shift()).rolling(3).sum()==3).values&cd
    if pl is not None: rng=np.random.default_rng(pl); k=s.sum(); s=np.zeros(len(s),bool); s[rng.choice(np.where(cd[:-11])[0],k,replace=False)]=True
    out=[];i=200
    while i<len(c)-11:
        if s[i]:
            e=c[i]; T=e+tp*a[i]; S=e-3*a[i]; x=None
            for j in range(i+1,i+11):
                if o[j]<=S or o[j]>=T: x=o[j]; break
                if l[j]<=S: x=S; break
                if h[j]>=T: x=T; break
            if x is None: x=c[j]
            out.append((g.index[j],(x/e-1-2e-4)*1000)); i=j
        i+=1
    R=pd.DataFrame(out,columns=['date','pnl']); o=[]
    for a_,b_ in (('2005','2012'),('2012','2024'),('2024','2027')):
        q=R[(R.date>=a_)&(R.date<b_)]; cc=q.pnl.cumsum(); o.append(f'n{len(q)} w{(q.pnl>0).mean() if len(q) else 0:.2f} {q.pnl.sum():+.0f} dd{(cc-cc.cummax()).min() if len(q) else 0:.0f}')
    return ' | '.join(o)
print('US-below & gold-above days',int(((g.close>g.close.rolling(200).mean()).values&us).sum()))
for tp in (0.3,0.8):
    print(f'gold tp{tp} real  (totals per span)',sim(tp))
    for k in range(3): print('   rand',sim(tp,1600+k))

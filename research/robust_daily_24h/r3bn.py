# Round 61b: re-check 'union' rule (3-down OR RSI4<25 OR %R10<-80, above 200-day, TP 0.3 ATR, stop 3 ATR) that failed only on the 1990-2011 drop ($761). Daily Yahoo, 8 indices, $1k notional each (basket), cost 0.03%. Crash check now 2000-2011.
import numpy as np, pandas as pd, wsearch as W, sigs
SY=['^GSPC','^NDX','^FTSE','^N225','^FCHI','^GDAXI','^AXJO','^HSI']
def sim(sym,specs):
    d=W.d[sym]; D=pd.DataFrame({'High':d.high,'Low':d.low,'Close':d.close}); s=np.zeros(len(D))
    for sp in specs: s=np.maximum(s,sigs.make(sp,D,None))
    c=d.close.values; h=d.high.values; l=d.low.values; o=d.open.values; a=(d.high-d.low).rolling(14).mean().values; out=[]; i=200
    while i<len(c)-1:
        if s[i]:
            e=c[i]; T=e+0.3*a[i]; S=e-3*a[i]; x=None
            for j in range(i+1,len(c)):
                if o[j]<=S or o[j]>=T: x=o[j]; break
                if l[j]<=S: x=S; break
                if h[j]>=T: x=T; break
            if x is None: break
            out.append((d.index[j],(x/e-1-3e-4)*1000)); i=j
        i+=1
    return pd.DataFrame(out,columns=['date','pnl'])
for name,specs in (('3-down only',[('downN',3)]),('union 3down|rsi4|wr10',[('downN',3),('rsi',4,25),('wr',10,80)])):
    A=pd.concat([sim(s,specs) for s in SY]).sort_values('date'); o=[]
    for a,b in (('2000','2012'),('2012','2024'),('2024','2027')):
        q=A[(A.date>=a)&(A.date<b)]; y=(min(pd.Timestamp(b),pd.Timestamp('2026-12-05'))-pd.Timestamp(a)).days/365; cc=q.pnl.cumsum(); dd=cc-cc.cummax()
        o.append(f'n{len(q)} w{(q.pnl>0).mean():.2f} {q.pnl.sum()/y:+.0f}/yr dd{dd.min():.0f} ({q.date.iloc[dd.values.argmin()].date() if len(q) else ""})')
    print(f'{name:24s}',' | '.join(o))

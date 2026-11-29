# tradingagents crypto paper books on Binance vs Yahoo, real $ at paper sizes
import sys; sys.path.insert(0,'/home/user/aud')
import io, contextlib
with contextlib.redirect_stdout(io.StringIO()): from t7_alts import bn, yh
import numpy as np, pandas as pd
def brk(d,kind,q):
    o,h,l,cl=d.open,d.high,d.low,d.close; rg=h-l
    if kind=='nr4': U,D=h.shift(),l.shift(); ok=(rg<=rg.rolling(4).min()).shift().fillna(False)
    else: U,D=o+0.5*rg.shift(),o-0.5*rg.shift(); ok=pd.Series(True,index=d.index)
    up,dn=(h>=U)&ok,(l<=D)&ok; eL,eS=np.maximum(U,o),np.minimum(D,o)
    pnl=np.where(up&dn,-(U-D)*q,np.where(up,(cl-eL)*q,np.where(dn,(eS-cl)*q,0.0)))
    c1=(6.4*q+2e-4*cl*q) if q==0.01 else 7e-4*cl*q
    return pd.Series(pnl,index=d.index).fillna(0)-((up|dn)*1+(up&dn)*1)*c1
for src,f in (('Yahoo',yh),('Binance',bn)):
    b=f('BTC'); e=f('ETH')
    for nm,x in (('BTC NR4 0.01',brk(b,'nr4',0.01)),('BTC Williams k0.5 0.01',brk(b,'w',0.01)),('ETH Williams 0.1',brk(e,'w',0.1)),('ETH NR4 0.1',brk(e,'nr4',0.1))):
        o=[]
        for a in ('2018','2024'):
            y=x.loc[a:'2026-11-28']; eq=y.cumsum(); yrs=(y.index[-1]-y.index[0]).days/365.25
            o.append(f'since {a} {y.sum()/yrs:+.0f}/yr drop {(eq-eq.cummax()).min():.0f}')
        print(src,nm,' | '.join(o),' | 2025',round(x.loc['2025'].sum()))

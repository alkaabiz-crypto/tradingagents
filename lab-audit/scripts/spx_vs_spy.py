import yfinance as yf, pandas as pd, numpy as np
def D(s):
    d=yf.Ticker(s).history(start='2000-01-01',auto_adjust=False); d.index=d.index.tz_localize(None).normalize(); return d
spy=D('SPY'); gs=D('^GSPC')
def leg(c, mult, lot=0.14, spr=0.40):
    sig=(c<=c.rolling(10).min()).values; pos=np.zeros(len(c)); left=0
    for i in range(len(c)):
        if sig[i]: left=3
        pos[i]=1 if left>0 else 0; left-=1 if left>0 else 0
    p=pd.Series(pos,index=c.index).shift().fillna(0)
    return p*c.diff().fillna(0)*mult*lot-(p.diff()>0)*spr*lot, pd.Series(sig,index=c.index)
a,sa=leg(spy.Close,10); b,sb=leg(gs.Close,1)
# scale to today's price level as well
for nm,x in (('SPY x10',a),('^GSPC',b)):
    for per in (('2014','2023'),('2024','2026')):
        y=x.loc[per[0]:per[1]]; eq=y.cumsum(); yrs=(y.index[-1]-y.index[0]).days/365.25
        print(nm,per,'total %.0f /yr %.0f drop %.0f'%(y.sum(),y.sum()/yrs,(eq-eq.cummax()).min()))
print('signal days differ 2014+:', int((sa.loc['2014':]!=sb.loc['2014':].reindex(sa.loc['2014':].index).fillna(False)).sum()), 'of', int(sb.loc['2014':].sum()))

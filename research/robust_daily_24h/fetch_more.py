import json,urllib.request,pandas as pd,numpy as np,time
def y(sym):
    u=f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(sym)}?interval=1d&period1=0&period2=1800000000"
    r=json.load(urllib.request.urlopen(urllib.request.Request(u,headers={"User-Agent":"Mozilla/5.0"}),timeout=60))["chart"]["result"][0]
    q=r["indicators"]["quote"][0]; off=r['meta'].get('gmtoffset',0)
    idx=(pd.to_datetime(np.array(r["timestamp"])+off,unit="s")).normalize()   # exchange-local date
    D=pd.DataFrame({k:q[k] for k in ("open","high","low","close")},index=idx).dropna(); return D[~D.index.duplicated(keep='last')]
import urllib.parse
d=pd.read_pickle('daily.pkl'); E={}
for s,etf in [('^FTSE','EWU'),('^N225','EWJ'),('^FCHI','EWQ'),('^AXJO','EWA'),('^HSI','EWH'),('^STOXX50E','FEZ')]:
    D=y(s); d[s]=D; e=y(etf).close
    r1=D.close.pct_change(); r2=e.pct_change(); j=pd.concat([r1,r2],axis=1,sort=True).dropna()
    cs={L:round(j.iloc[:,0].shift(L).corr(j.iloc[:,1]),3) for L in (-1,0,1)}
    hl=((D.high>D.low)&(D.high!=D.open)).astype(int).groupby(D.index.year).mean()
    print(s,D.index[0].date(),len(D),'corr vs',etf,cs,'first year with real H/L',hl[hl>0.9].index.min())
    time.sleep(1)
pd.to_pickle(d,'daily2.pkl')

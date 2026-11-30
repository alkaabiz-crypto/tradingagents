import sys; sys.path.insert(0,'/home/user/dca_fxc')
import lib, audit, numpy as np, pandas as pd, json, urllib.request
for p,sym in [('EURUSD','EURUSD=X'),('GBPUSD','GBPUSD=X'),('USDJPY','JPY=X'),('AUDUSD','AUDUSD=X')]:
    lib.init(p); M=lib.M; t=pd.to_datetime(M['t'],unit='m'); c=M['c']
    u=f"https://query1.finance.yahoo.com/v8/finance/chart/{sym}?interval=1d&period1=1388534400&period2=1795000000"
    r=json.load(urllib.request.urlopen(urllib.request.Request(u,headers={"User-Agent":"Mozilla/5.0"}),timeout=60))["chart"]["result"][0]
    ts=pd.to_datetime(r["timestamp"],unit="s"); y=pd.Series(r["indicators"]["quote"][0]["close"],index=ts.tz_localize('UTC').tz_convert('Europe/London').tz_localize(None).normalize()).dropna()
    y=y[~y.index.duplicated()]
    out={}
    for lag in range(-2,3):  # our close at London-day end shifted
        lt=t.tz_localize('UTC').tz_convert('Europe/London').tz_localize(None)
        s=pd.Series(c,index=lt.normalize()).groupby(level=0).last()
        j=pd.concat([s.shift(lag),y],axis=1,keys=['d','y']).dropna(); rc=j.pct_change().dropna()
        w=rc[rc.index.month.isin([1,2,12])]; sm=rc[rc.index.month.isin([6,7,8])]
        out[lag]=(round(rc.d.corr(rc.y),3),round(w.d.corr(w.y),3),round(sm.d.corr(sm.y),3))
    print(p,'London-day closes vs Yahoo (London-dated) corr all/winter/summer by lag:',out,flush=True)

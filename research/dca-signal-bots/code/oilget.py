import json, urllib.request, pandas as pd, sys
S={"wti":"CL=F","brent":"BZ=F","rbob":"RB=F","ho":"HO=F","uso":"USO","ovx":"^OVX","usdcad":"CAD=X","xle":"XLE","vix":"^VIX","gspc":"^GSPC","ndx":"^NDX","dxy":"DX-Y.NYB","tnx":"^TNX","gold":"GC=F"}
for k,s in S.items():
    u=f"https://query1.finance.yahoo.com/v8/finance/chart/{s}?interval=1d&period1=1293840000&period2=1796000000"
    r=json.load(urllib.request.urlopen(urllib.request.Request(u,headers={"User-Agent":"Mozilla/5.0"}),timeout=60))["chart"]["result"][0]
    q=r["indicators"]["quote"][0]; tz=r['meta'].get('exchangeTimezoneName','UTC')
    idx=pd.to_datetime(r["timestamp"],unit="s",utc=True).tz_convert(tz).tz_localize(None).normalize()
    D=pd.DataFrame({c.capitalize():q[c] for c in ("open","high","low","close")},index=idx).dropna(); D.index.name='Date'
    D=D[~D.index.duplicated(keep='last')]; D.to_csv(f'oil/{k}.csv'); print(k,len(D),D.index[0].date(),D.index[-1].date(),tz)

import json,urllib.request,pandas as pd,numpy as np,time
TK=['AAPL','MSFT','NVDA','AMZN','GOOGL','META','TSLA','JPM','V','MA','UNH','HD','PG','JNJ','XOM','CVX','KO','PEP','COST','WMT','DIS','NFLX','AMD','INTC','CSCO','ORCL','ADBE','CRM','BAC','WFC','PFE','MRK','ABBV','MCD','NKE','BA','CAT','GS','IBM','QCOM',
    'TXN','HON','MMM','GE','LLY','AMGN','MDT','ABT','TMO','LOW','SBUX','UPS','LMT','DE','CL','KMB','GIS','MO','T','VZ','F','GM','AXP','C','MS','BLK','SPGI','ADP','AVGO','ACN']
def y(sym):
    u=f"https://query1.finance.yahoo.com/v8/finance/chart/{sym}?interval=1d&period1=0&period2=1800000000"
    r=json.load(urllib.request.urlopen(urllib.request.Request(u,headers={"User-Agent":"Mozilla/5.0"}),timeout=60))["chart"]["result"][0]
    q=r["indicators"]["quote"][0]; idx=pd.to_datetime(np.array(r["timestamp"])+r['meta'].get('gmtoffset',0),unit='s').normalize()
    D=pd.DataFrame({k:q[k] for k in ("open","high","low","close")},index=idx).dropna(); return D[~D.index.duplicated(keep='last')]
S={}
for t in TK:
    try: S[t]=y(t)
    except Exception as e: print(t,e)
    time.sleep(0.5)
pd.to_pickle(S,'stocks_long.pkl')
old=pd.read_pickle('/home/user/hd/vp/stocks.pkl')
for t in list(S)[:40]:
    if t in old:
        a=S[t].close.pct_change(); b=old[t].close.pct_change(); j=pd.concat([a,b],axis=1).dropna()
        if j.corr().iloc[0,1]<0.95: print('2nd-source mismatch',t,j.corr().iloc[0,1])
print(len(S),{t:str(S[t].index[0].date()) for t in list(S)[:10]})

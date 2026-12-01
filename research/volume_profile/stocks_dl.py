import requests, pandas as pd, time
T=['AAPL','MSFT','NVDA','AMZN','GOOGL','META','TSLA','JPM','V','MA','UNH','HD','PG','JNJ','XOM','CVX','KO','PEP','COST','WMT','DIS','NFLX','AMD','INTC','CSCO','ORCL','ADBE','CRM','BAC','WFC','PFE','MRK','ABBV','MCD','NKE','BA','CAT','GS','IBM','QCOM']
out={}
for s in T:
    r=requests.get(f'https://query1.finance.yahoo.com/v8/finance/chart/{s}',params=dict(period1=1325376000,period2=int(time.time()),interval='1d'),headers={'User-Agent':'Mozilla/5.0'},timeout=30).json()['chart']['result'][0]
    q=r['indicators']['quote'][0]; X=pd.DataFrame({k:q[k] for k in ['open','high','low','close']},index=pd.to_datetime(r['timestamp'],unit='s').normalize()).dropna()
    out[s]=X; print(s,len(X),flush=True)
pd.to_pickle(out,'stocks.pkl')

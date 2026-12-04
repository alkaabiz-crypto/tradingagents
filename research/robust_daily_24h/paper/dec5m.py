import json, urllib.request, urllib.parse, pandas as pd, numpy as np
DEC={'^GSPC':'15:55','^NDX':'15:55','^FTSE':'16:25','^N225':'14:55','^FCHI':'17:25','^AXJO':'15:55','^HSI':'15:55','^GDAXI':'17:25','^DJI':'15:55','^STOXX50E':'17:25'}
def dec_prices(sym):
    """Index price at the backtest decision time (exchange-local), one value per day, from Yahoo 5-minute bars (last ~60 days).
    Uses the close of the 5-min bar that ENDS at the decision time; returns (Series of decision prices, DataFrame of 5-min bars in UTC)."""
    u=f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(sym)}?interval=5m&range=60d"
    r=json.load(urllib.request.urlopen(urllib.request.Request(u,headers={"User-Agent":"Mozilla/5.0"}),timeout=60))["chart"]["result"][0]
    tz=r['meta']['exchangeTimezoneName']; q=r['indicators']['quote'][0]
    B=pd.DataFrame({k:q[k] for k in ('open','high','low','close')},index=pd.to_datetime(r['timestamp'],unit='s',utc=True)).dropna()
    lt=B.index.tz_convert(tz); hh,mm=map(int,DEC[sym].split(':')); m=lt.hour*60+lt.minute
    sel=B[m<=hh*60+mm-5]; ls=lt[m<=hh*60+mm-5]
    s=sel.close.groupby(ls.tz_localize(None).normalize()).last()
    endt=sel.index.to_series().groupby(ls.tz_localize(None).normalize()).last()+pd.Timedelta(minutes=5)
    return s, endt, B

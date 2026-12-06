import json, pandas as pd, numpy as np
D='/home/user/st/data/yd/'
def yd(sym):
    j=json.load(open(D+sym+'.json'))['chart']['result'][0]; q=j['indicators']['quote'][0]
    tz=j['meta']['exchangeTimezoneName']
    idx=pd.to_datetime(j['timestamp'],unit='s',utc=True).tz_convert(tz).tz_localize(None).normalize()
    df=pd.DataFrame({k:q[k] for k in ('open','high','low','close')},index=idx).dropna()
    df=df[~df.index.duplicated(keep='last')]
    return df

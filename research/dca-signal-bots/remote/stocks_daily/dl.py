# Download split-adjusted daily OHLC: Yahoo v8 chart (2010-) and Nasdaq historical API (second source, ~10 years).
import json, sys, time, urllib.request, pandas as pd, numpy as np
UA={'User-Agent':'Mozilla/5.0','Accept':'application/json'}
def get(u):
    for k in range(4):
        try: return urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=60).read()
        except Exception as e: print('retry',u[:80],e); time.sleep(3)
    raise RuntimeError(u)
def yahoo(s):
    j=json.loads(get(f'https://query1.finance.yahoo.com/v8/finance/chart/{s}?period1=1262304000&period2=1800000000&interval=1d&events=split%7Cdiv'))['chart']['result'][0]
    q=j['indicators']['quote'][0]; t=pd.to_datetime(j['timestamp'],unit='s',utc=True).tz_convert('America/New_York').tz_localize(None).normalize()
    D=pd.DataFrame({'Open':q['open'],'High':q['high'],'Low':q['low'],'Close':q['close']},index=t).dropna()
    D=D[~D.index.duplicated(keep='last')]
    sp=j.get('events',{}).get('splits',{})
    S=pd.DataFrame([(pd.to_datetime(v['date'],unit='s',utc=True).tz_convert('America/New_York').tz_localize(None).normalize(),v['numerator']/v['denominator']) for v in sp.values()],columns=['date','ratio'])
    return D,S
def nasdaq(s):
    j=json.loads(get(f'https://api.nasdaq.com/api/quote/{s}/historical?assetclass=stocks&fromdate=2010-01-01&todate=2026-12-31&limit=9999'))
    r=j['data']['tradesTable']['rows']; f=lambda x: float(x.replace('$','').replace(',',''))
    D=pd.DataFrame({'Open':[f(x['open']) for x in r],'High':[f(x['high']) for x in r],'Low':[f(x['low']) for x in r],'Close':[f(x['close']) for x in r]},index=pd.to_datetime([x['date'] for x in r],format='%m/%d/%Y'))
    return D.sort_index()
if __name__=='__main__':
    for s in sys.argv[1:]:
        D,S=yahoo(s); D.to_csv(f'data/{s}_yahoo.csv'); S.to_csv(f'data/{s}_splits.csv',index=False)
        N=nasdaq(s); N.to_csv(f'data/{s}_nasdaq.csv')
        print(s,len(D),D.index[0].date(),D.index[-1].date(),'nasdaq',len(N),N.index[0].date(),N.index[-1].date(),'splits',S.values.tolist(),flush=True)
        time.sleep(1)

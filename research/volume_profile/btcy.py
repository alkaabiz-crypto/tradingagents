import requests, pandas as pd, time, sys, os
y=int(sys.argv[1]); f=f'btc_{y}.pkl'
if os.path.exists(f): sys.exit()
u='https://data-api.binance.vision/api/v3/klines'; out=[]; t=int(pd.Timestamp(f'{y}-01-01').timestamp()*1000); end=min(int(pd.Timestamp(f'{y+1}-01-01').timestamp()*1000),int(pd.Timestamp('2026-11-30').timestamp()*1000))
while t<end:
    r=None
    for a in range(6):
        try: r=requests.get(u,params=dict(symbol='BTCUSDT',interval='1m',startTime=t,endTime=end-1,limit=1000),timeout=30).json(); break
        except Exception: time.sleep(2*(a+1))
    if not r: break
    out+=[x[:5] for x in r]; t=r[-1][0]+60000
X=pd.DataFrame(out,columns=['t','o','h','l','c']); X.index=pd.to_datetime(X.t,unit='ms'); X[['o','h','l','c']].astype('float32').to_pickle(f); print(y,len(X))

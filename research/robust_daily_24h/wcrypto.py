import json,urllib.request,pandas as pd,numpy as np,wsearch as W,time
def kl(sym):
    out=[]; st=0
    while True:
        u=f"https://data-api.binance.vision/api/v3/klines?symbol={sym}&interval=1d&limit=1000&startTime={st}"
        k=json.load(urllib.request.urlopen(u,timeout=60))
        if not k: break
        out+=k; st=k[-1][0]+86400000
        if len(k)<1000: break
    D=pd.DataFrame([[x[1],x[2],x[3],x[4]] for x in out],columns=['open','high','low','close'],index=pd.to_datetime([x[0] for x in out],unit='ms')).astype(float); return D
CO=['BTC','ETH','BNB','XRP','ADA','SOL','DOGE','LTC','LINK','DOT','TRX','BCH','XLM','ETC','AVAX','ATOM','UNI','FIL','NEAR','ALGO','VET','XTZ','EOS','NEO','ZEC','DASH','XMR']
rows=[]
for c in CO:
    try: X=kl(c+'USDT')
    except Exception as e: print(c,e); continue
    if len(X)<900: continue
    px=X.close.iloc[-1]; cost=px*(0.0001 if c=='BTC' else 0.0005 if c=='ETH' else 0.001)
    b=W.bdict(*W.GRID[4242],X,lot=1000/px,spread=cost*0.8,slip=cost*0.2)
    st=str((X.index[0]+pd.Timedelta(days=400)).date()); res=[]
    for p in ('natural','high_first'):
        r,R=W.dcad.replay(X,b,W.vix,start=st,end='2026-11-30',path=p); R['date']=pd.DatetimeIndex(R.date); res.append(R)
    pl=[]
    for sd in range(5):
        b2=dict(b,placebo=sd); r,R2=W.dcad.replay(X,b2,W.vix,start=st,end='2026-11-30',path='natural'); R2['date']=pd.DatetimeIndex(R2.date); pl.append(W.stats(R2,'2018-01-01','2026-12-01')[2])
    a=[W.stats(R,'2018-01-01','2024-01-01') for R in res]; n=[W.stats(R,'2024-01-01','2026-12-01') for R in res]
    rows.append(dict(c=c,start=st,pre24=min(x[2] for x in a),win=a[0][1],dd=min(x[3] for x in a),since24=min(x[2] for x in n),dd24=min(x[3] for x in n),random_all=np.median(pl),real_all=W.stats(res[0],'2018-01-01','2026-12-01')[2]))
    time.sleep(0.3)
T=pd.DataFrame(rows).set_index('c'); print(T.round(1).to_string())
print('positive pre-2024',(T.pre24>0).mean().round(2),'since 2024',(T.since24>0).mean().round(2),'real beats random',(T.real_all>T.random_all).mean().round(2))

# Round 17: 3-down quick split (TP 0.3/0.8 ATR, stop 3, above 200-day via sigs downN) on Binance daily (00:00 UTC bars). BTC/ETH + 10 unseen coins. $1k notional, cost 0.02% BTC/ETH, 0.1% others. Random-entry check.
import numpy as np, pandas as pd, os, json, time, urllib.request, wsearch as W, sigs
CO='BTC ETH BNB XRP ADA SOL DOGE LTC LINK DOT AVAX TRX'.split()
def kl(sym):
    out=[]; st=1500000000000
    while True:
        u=f'https://data-api.binance.vision/api/v3/klines?symbol={sym}USDT&interval=1d&limit=1000&startTime={st}'
        r=json.load(urllib.request.urlopen(u,timeout=60))
        if not r: break
        out+=r; st=r[-1][0]+86400000
        if len(r)<1000: break
        time.sleep(0.3)
    D=pd.DataFrame([[float(x) for x in k[1:5]] for k in out],columns=['open','high','low','close'],index=pd.to_datetime([k[0] for k in out],unit='ms'))
    return D.iloc[:-1]  # drop today's unfinished bar
if os.path.exists('bin_daily.pkl'): B=pd.read_pickle('bin_daily.pkl')
else: B={c:kl(c) for c in CO}; pd.to_pickle(B,'bin_daily.pkl')
def tr(X,tp,cost,pl=None):
    D=X.rename(columns=str.title); s=sigs.make(('downN',3),D,None)
    if pl is not None:
        up=(D.Close>D.Close.rolling(200).mean()).values; rng=np.random.default_rng(pl); k=int(s.sum()); s=np.zeros(len(s)); s[rng.choice(np.where(up)[0],k,replace=False)]=1
    px=X.close.iloc[-1]; lot=1000/px; c=cost*px
    b=dict(sig='pre',sigarr=s,dirm='long',win='once',step=1.0,stepm=1.0,ne=0,lots=[lot],tp=tp,stop=3.0,exit='none',addm=1,spread=c*0.75,slip=c*0.25)
    r,R=W.dcad.replay(X,b,W.vix,start='2018-01-01',end='2027-01-01',path='high_first'); R['date']=pd.DatetimeIndex(R.date); return R
def split(X,cost,pl=None): return pd.concat([tr(X,0.3,cost,pl).assign(pnl=lambda x:x.pnl/2),tr(X,0.8,cost,pl).assign(pnl=lambda x:x.pnl/2)])
ER=(('2018','2020',2),('2020','2024',4),('2024','2027',2.9))
def era(R):
    o=[]
    for a,b,y in ER:
        q=R[(R.date>=a)&(R.date<b)].sort_values('date'); eq=q.pnl.cumsum(); dd=(eq-eq.cummax()).min() if len(q) else 0
        o.append((len(q),(q.pnl>0).mean() if len(q) else 0,q.pnl.sum()/y,dd))
    return o
for c in CO:
    cost=0.0002 if c in ('BTC','ETH') else 0.001
    X=B[c]; r=era(split(X,cost)); rr=[era(split(X,cost,pl=300+k)) for k in range(10)]
    beat=sum(all(r[i][2]>q[i][2] for i in range(3)) for q in rr)
    print(f'{c:5s}',' | '.join(f'n{n} w{w:.2f} {p:+.0f}/yr dd{d:.0f}' for n,w,p,d in r),f'| beats random in all eras {beat}/10',flush=True)

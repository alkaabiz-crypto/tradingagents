import sys; sys.path.insert(0,'/mnt/project-files/tradingagents-lab')
import cryptofeed, numpy as np, pandas as pd, yfinance as yf, json, urllib.request, time
def bn(base):
    u=f'https://query1.finance.yahoo.com/v8/finance/chart/{base}-USD?period1=1500000000&period2={int(time.time())}&interval=1d'
    r=cryptofeed.chart(u)['chart']['result'][0]; assert r['meta']['source']=='binance'; q=r['indicators']['quote'][0]
    d=pd.DataFrame({k:q[k] for k in ('open','high','low','close')},index=pd.to_datetime(r['timestamp'],unit='s').normalize()); return d.iloc[:-1]
def yh(base):
    y=yf.Ticker(base+'-USD').history(start='2017-01-01',auto_adjust=False); y.index=y.index.tz_localize(None).normalize(); y.columns=[c.lower() for c in y.columns]; return y[['open','high','low','close']].iloc[:-1]
def straddle(d,U,D,ok,bp):  # % of notional per day, both-hit = full range loss, cost bp per trade
    o,h,l,c=d.open,d.high,d.low,d.close; up=(h>=U)&ok; dn=(l<=D)&ok; eL=np.maximum(U,o); eS=np.minimum(D,o)
    r=np.where(up&dn,-(U-D)/o,np.where(up,(c-eL)/o,np.where(dn,(eS-c)/o,0.0)))
    return pd.Series(r,index=d.index).fillna(0)-((up|dn)*1+(up&dn)*1)*bp/1e4
def rules(d,bp):
    o,h,l,c=d.open,d.high,d.low,d.close; rg=h-l; T=pd.Series(True,index=d.index)
    nr=lambda n:(rg<=rg.rolling(n).min()).shift().fillna(False)
    return {'Williams k0.5':straddle(d,o+0.5*rg.shift(),o-0.5*rg.shift(),T,bp),'NR4':straddle(d,h.shift(),l.shift(),nr(4),bp),'NR7':straddle(d,h.shift(),l.shift(),nr(7),bp)}
rows=[]
for base,bp,exp in (('ETH',7,300),('XRP',20,500),('ADA',20,500),('XLM',20,500),('DOGE',20,500)):
    try: B=bn(base); Y=yh(base)
    except Exception as e: print(base,'ERR',e); continue
    for src,d in (('Yahoo',Y),('Binance',B)):
        for k,r in rules(d,bp).items():
            r=r*exp
            for a in ('2018','2024'):
                x=r.loc[a:'2026-11-28']; eq=x.cumsum(); yrs=(x.index[-1]-x.index[0]).days/365.25; t=x[x!=0]
                rows.append(dict(coin=base,rule=k,src=src,since=a,usd_yr=round(x.sum()/yrs),drop=round((eq-eq.cummax()).min()),t=round(t.mean()/t.std()*np.sqrt(len(t)),2)))
R=pd.DataFrame(rows); print(R.pivot_table(index=['coin','rule','since'],columns='src',values=['usd_yr','t']).to_string())

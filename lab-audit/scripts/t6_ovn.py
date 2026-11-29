import numpy as np, pandas as pd, yfinance as yf
from load import load_hd, ny
X=load_hd('NSXUSD'); L=ny(X); hm=L.hour*60+L.minute; d=L.tz_localize(None).normalize()
def at(m, col='c'): k=hm==m; return pd.Series(X[col].values[k],index=d[k]).groupby(level=0).last()
c1600=at(959); o931=at(930,'o'); o935=at(935,'o'); o1000=at(1000,'o'); o925=at(925,'o')
y=yf.Ticker('^NDX').history(start='2012-01-01',auto_adjust=False); y.index=y.index.tz_localize(None).normalize()
j=pd.concat([y.Close.rename('yc'),y.Open.rename('yo'),c1600.rename('c'),o931.rename('o930'),o935.rename('o935'),o925.rename('o925')],axis=1); print(j.notna().sum().to_dict()); j=j.dropna()
up=(j.yc>j.yc.rolling(200).mean())
def run(buy,sell,cost=3.62,lot=0.05):
    r=(sell.shift(-1)-buy-cost)*lot; r=r.where(up,0.0)
    return r
for nm,(b,s) in {'Yahoo close->Yahoo open (paper/backtest)':(j.yc,j.yo),'1-min 16:00 -> 9:30 open':(j.c,j.o930),'16:00 -> 9:35':(j.c,j.o935),'16:00 -> 9:25 pre':(j.c,j.o925)}.items():
    r=run(b,s)
    out=[]
    for a,bb in (('2014','2023'),('2024','2026')):
        x=r.loc[a:bb]; eq=x.cumsum(); yrs=(x.index[-1]-x.index[0]).days/365.25; sc=(x*(j.yc.iloc[-1]/j.yc).loc[a:bb])
        out.append(f'{a}-{bb}: {x.sum()/yrs:+.0f}/yr drop {(eq-eq.cummax()).min():.0f} (today px {sc.sum()/yrs:+.0f}/yr)')
    print(nm,' | '.join(out))
print('median |Yahoo open - 9:30 1min open| pts', (j.yo-j.o930).abs().median().round(1), ' median |Yahoo open - prev close| / gap(9:30)', ((j.yo-j.yc.shift())/(j.o930-j.yc.shift())).median().round(2))

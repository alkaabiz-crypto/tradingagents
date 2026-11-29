import numpy as np, pandas as pd, zipfile, glob, yfinance as yf
out=[]
for f in sorted(glob.glob('bn/BTCUSDT-1m-*.zip')):
    z=zipfile.ZipFile(f); d=pd.read_csv(z.open(z.namelist()[0]),header=None,usecols=[0,1,2,3,4])
    if isinstance(d.iloc[0,0],str): d=d.iloc[1:].astype(float)
    ts=d[0].astype(np.int64); ts=np.where(ts>1e14,ts//1000,ts)
    out.append(pd.DataFrame({'o':d[1].values,'h':d[2].values,'l':d[3].values,'c':d[4].values},index=pd.to_datetime(ts,unit='ms')))
X=pd.concat(out).sort_index(); X=X[~X.index.duplicated()]
B=X.groupby(X.index.normalize()).agg(open=('o','first'),high=('h','max'),low=('l','min'),close=('c','last'))
y=yf.Ticker('BTC-USD').history(start='2019-01-01',auto_adjust=False); y.index=y.index.tz_localize(None).normalize(); y.columns=[c.lower() for c in y.columns]
def brk(d,kind,q=0.01):
    o,h,l,cl=d.open,d.high,d.low,d.close; rg=h-l
    if kind=='nr4': U,D=h.shift(),l.shift(); ok=(rg<=rg.rolling(4).min()).shift().fillna(False)
    else: U,D=o+0.5*rg.shift(),o-0.5*rg.shift(); ok=pd.Series(True,index=d.index)
    up,dn=(h>=U)&ok,(l<=D)&ok; eL,eS=np.maximum(U,o),np.minimum(D,o)
    pnl=np.where(up&dn,-(U-D)*q,np.where(up,(cl-eL)*q,np.where(dn,(eS-cl)*q,0.0)))
    return pd.Series(pnl,index=d.index).fillna(0)-(up|dn)*(6.4*q+2e-4*cl*q)-(up&dn)*(6.4*q+2e-4*cl*q)
for kind in ('nr4','w'):
    a=brk(B,kind); b=brk(y.loc[:B.index[-1]],kind)
    ya=a.groupby(a.index.year).sum().round(0); yb=b.groupby(b.index.year).sum().round(0)
    print(kind,'Binance',ya.to_dict()); print(kind,'Yahoo  ',yb.to_dict())
    j=pd.concat([a,b],axis=1).dropna(); print(kind,'daily corr',round(j.corr().iloc[0,1],3))
rb=B.close.pct_change(); ry=y.close.pct_change(); j=pd.concat([rb,ry],axis=1).dropna(); print('close-ret corr',round(j.corr().iloc[0,1],4),'shift',round(j.iloc[:,0].shift(1).corr(j.iloc[:,1]),3))
j=pd.concat([B.add_prefix('b_'),y[['open','high','low','close']].add_prefix('y_')],axis=1).dropna()
for k in ('open','high','low','close'):
    dif=(j['y_'+k]/j['b_'+k]-1)*1e4; print(k,'yahoo-binance bp: median %.1f  mean abs %.1f'%(dif.median(),dif.abs().mean()))
print('range ratio yahoo/binance median',((j.y_high-j.y_low)/(j.b_high-j.b_low)).median().round(3))
# yahoo open vs binance price at other hours
for hh in (0,1,23):
    pass
yo=j.y_open; yc_prev=j.y_close.shift()
print('yahoo open == prior yahoo close share', ((yo-yc_prev).abs()/yo<1e-5).mean().round(3))
# Hourly rebuilt Yahoo dailies (as Plan A paper does), last 2 years
import time
h=yf.Ticker('BTC-USD').history(period='730d',interval='60m'); h.index=h.index.tz_convert('UTC').tz_localize(None)
H=h.groupby(h.index.normalize()).agg(open=('Open','first'),high=('High','max'),low=('Low','min'),close=('Close','last'),n=('Close','size')); H=H[H.n>=20]
for kind in ('nr4','w'):
    a=brk(B.loc[H.index[0]:],kind); b=brk(H.loc[:B.index[-1]],kind)
    print(kind,'2y Binance',a.groupby(a.index.year).sum().round(0).to_dict(),'| Yahoo hourly-rebuilt',b.groupby(b.index.year).sum().round(0).to_dict())

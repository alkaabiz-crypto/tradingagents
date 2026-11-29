# Plan A at 1x min lots: BTC/ETH legs on Binance daily (real exchange wicks) vs Yahoo; US500 leg from ^GSPC
import numpy as np, pandas as pd, zipfile, glob, yfinance as yf
def bn(s):
    out=[]
    for f in sorted(glob.glob(f'bnd/{s}-1d-*.zip')):
        z=zipfile.ZipFile(f); d=pd.read_csv(z.open(z.namelist()[0]),header=None,usecols=[0,1,2,3,4])
        if isinstance(d.iloc[0,0],str): d=d.iloc[1:].astype(float)
        ts=d[0].astype(np.int64); ts=np.where(ts>1e14,ts//1000,ts)
        out.append(pd.DataFrame({'open':d[1].values,'high':d[2].values,'low':d[3].values,'close':d[4].values},index=pd.to_datetime(ts,unit='ms').normalize()))
    X=pd.concat(out).sort_index(); return X[~X.index.duplicated()]
def yh(s):
    y=yf.Ticker(s).history(start='2017-01-01',auto_adjust=False); y.index=y.index.tz_localize(None).normalize(); y.columns=[c.lower() for c in y.columns]; return y
def brk(d,kind,q=0.01):
    o,h,l,cl=d.open,d.high,d.low,d.close; rg=h-l
    if kind=='nr4': U,D=h.shift(),l.shift(); ok=(rg<=rg.rolling(4).min()).shift().fillna(False)
    else: U,D=o+0.5*rg.shift(),o-0.5*rg.shift(); ok=pd.Series(True,index=d.index)
    up,dn=(h>=U)&ok,(l<=D)&ok; eL,eS=np.maximum(U,o),np.minimum(D,o)
    pnl=np.where(up&dn,-(U-D)*q,np.where(up,(cl-eL)*q,np.where(dn,(eS-cl)*q,0.0)))
    c1=(6.4*q+2e-4*cl*q)
    return pd.Series(pnl,index=d.index).fillna(0)-(up|dn)*c1-(up&dn)*c1
def eth(d,q=0.1):
    e=d.close; pe=(e>e.rolling(50).mean()).astype(float).shift().fillna(0); return pe*e.diff().fillna(0)*q-(pe.diff().abs()>0)*5e-4/2*e*q
def us(c,lot=0.14,spr=0.4):
    sig=(c<=c.rolling(10).min()).values; pos=np.zeros(len(c)); left=0
    for i in range(len(c)):
        if sig[i]: left=3
        pos[i]=1 if left>0 else 0; left-=1 if left>0 else 0
    p=pd.Series(pos,index=c.index).shift().fillna(0); return p*c.diff().fillna(0)*lot-(p.diff()>0)*spr*lot
gs=yh('^GSPC'); U=us(gs.close)
for src in ('Yahoo','Binance'):
    b=bn('BTCUSDT') if src=='Binance' else yh('BTC-USD'); e=bn('ETHUSDT') if src=='Binance' else yh('ETH-USD')
    L=pd.DataFrame({'US500':U,'NR4':brk(b,'nr4'),'Williams':brk(b,'w'),'ETH':eth(e)}).fillna(0)
    L=L.loc['2019':'2026-10-31']
    print(src, 'per year:'); print(L.groupby(L.index.year).sum().round(0).assign(total=lambda x:x.sum(axis=1)).T.to_string())
    for a in ('2019','2024'):
        t=L.loc[a:].sum(axis=1); eq=t.cumsum(); yrs=(t.index[-1]-t.index[0]).days/365.25
        print(f'  since {a}: {t.sum():+.0f} = {t.sum()/yrs:+.0f}/yr, worst drop {(eq-eq.cummax()).min():.0f}')

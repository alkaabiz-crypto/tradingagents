import numpy as np, pandas as pd, wweek, sigs, wsearch as W, wport2 as P
def daily_trades(specs,tp,placebo=None):
    out=[]; d=W.d
    for m in ['^GSPC','^NDX','^GDAXI','^FTSE','^N225','^FCHI','^AXJO','^HSI']:
        X=d[m]; D=X.rename(columns=str.title); s=np.zeros(len(D))
        for sp in specs: s=np.maximum(s,sigs.make(sp,D,None))
        if placebo is not None:
            up=(D.Close>D.Close.rolling(200).mean()).values; rng=np.random.default_rng(placebo+hash(m)%1000); k=int(s.sum()); s=np.zeros(len(s)); s[rng.choice(np.where(up)[0],k,replace=False)]=1
        px=X.close.iloc[-1]; lot=0.14*d['^GSPC'].close.iloc[-1]/px; cost=P.CP[m]/100*px
        b=dict(sig='pre',sigarr=s,dirm='long',win='once',step=1.0,stepm=1.0,ne=0,lots=[lot],tp=tp,stop=3.0,exit='none',addm=1,spread=cost*0.75,slip=cost*0.25)
        r,R=W.dcad.replay(X,b,W.vix,start=P.ST.get(m,'1990-01-02'),end='2012-01-01',path='high_first'); R['m']=m; out.append(R)
    return pd.concat(out).sort_values('date')
for sp,tp in [(('w_wr',4,90),0.3),(('w_wr',4,90),0.8),(('w_low',8),0.8),(('w_rsi',2,10),0.5),(('w_ibs',0.2),0.3),(('w_down',2),0.3)]:
    a=W.stats(daily_trades([sp],tp),'1990-01-01','2012-01-01')
    rn=[W.stats(daily_trades([sp],tp,placebo=900+k),'1990-01-01','2012-01-01')[2] for k in range(5)]
    print(sp,tp,'1990-2011 n',a[0],'win',a[1],f'{a[2]:+.0f}/yr dd{a[3]:.0f}','random $/yr median',np.median(rn),flush=True)

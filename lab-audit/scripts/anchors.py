import sys, numpy as np, pandas as pd, yfinance as yf
from load import load_hd, ny
for p,ys,yclose in (('SPXUSD','^GSPC',True),('NSXUSD','^NDX',True),('XAUUSD','GC=F',False)):
    X=load_hd(p); L=ny(X); r=np.abs(np.log(X.c).diff()).values
    df=pd.DataFrame({'r':r,'m':L.month,'hm':L.hour*60+L.minute,'dow':L.dayofweek})
    out=[p, str(X.index[0]), str(X.index[-1])]
    for mon in (1,7):
        g=df[df.m==mon].groupby('hm').r.mean()
        if p!='XAUUSD':
            pre=g.loc[540:567].mean(); at=g.loc[569:572]; out.append(f'm{mon} spike at {int(at.idxmax())//60}:{int(at.idxmax())%60:02d} x{at.max()/pre:.1f}')
        cnt=df[(df.m==mon)&(df.dow<4)].groupby('hm').size().reindex(range(1440),fill_value=0)
        out.append(f'm{mon} bars 17:00-17:59 NY {cnt.loc[1020:1079].mean()/cnt.median():.2f} of median')
    if yclose:
        m=(L.hour*60+L.minute)<=959
        s=pd.Series(X.c.values[m],index=L[m].tz_localize(None).normalize()).groupby(level=0).last()
        y=yf.Ticker(ys).history(start='2012-01-01',auto_adjust=False).Close; y.index=y.index.tz_localize(None).normalize()
        j=pd.concat([s,y],axis=1,keys=['d','y']).dropna(); rc=j.pct_change().dropna()
        for nm,mm in (('winter',[12,1,2]),('summer',[6,7,8])):
            x=rc[rc.index.month.isin(mm)]; out.append(f'{nm} corr {x.d.corr(x.y):.3f}')
        out.append(f'shift corr +1 {rc.d.shift(1).corr(rc.y):.3f}; median |lvl diff| {np.median(np.abs(j.d-j.y)/j.y)*1e4:.1f}bp')
    print(' | '.join(out), flush=True)

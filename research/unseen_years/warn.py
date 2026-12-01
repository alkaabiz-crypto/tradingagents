import pandas as pd, numpy as np
M='macro/'
def f(s):
    x=pd.read_csv(M+s+'.csv',index_col=0,parse_dates=True).iloc[:,0]; return pd.to_numeric(x,errors='coerce').dropna()
def daily_lag(x): x=x.copy(); x.index=x.index+pd.Timedelta(days=1); return x   # known next day
def monthly_lag(x,days): x=x.copy(); x.index=x.index+pd.DateOffset(months=1)+pd.Timedelta(days=days); return x
idx=pd.bdate_range('1985-01-01','2026-12-31')
def on(x): return x.reindex(idx,method='ffill')
sp=on(daily_lag(f('DBAA')-f('DAAA')).dropna())
t2=on(daily_lag(f('T10Y2Y'))); t3=on(daily_lag(f('T10Y3M')))
u=f('UNRATE'); u3=u.rolling(3).mean(); sahm=on(monthly_lag(u3-u3.rolling(12).min(),9))
ff=f('FEDFUNDS'); hk=on(monthly_lag(ff-ff.shift(12),1))
inv2=(t2<0).astype(float); inv3=(t3<0).astype(float)
WARN={
 'curve2_now':t2<0,'curve2_12m':inv2.rolling(252,min_periods=1).max()>0,'curve2_24m':inv2.rolling(504,min_periods=1).max()>0,
 'curve3_now':t3<0,'curve3_12m':inv3.rolling(252,min_periods=1).max()>0,
 'credit_z1':(sp-sp.rolling(252).mean())/sp.rolling(252).std()>1,'credit_up20':sp-sp.shift(63)>0.20,
 'sahm05':sahm>=0.5,'sahm03':sahm>=0.3,'hike1':hk>1.0,'hike05':hk>0.5,
}
WARN={k:v.fillna(False).astype(bool) for k,v in WARN.items()}
if __name__=='__main__':
    for k,v in WARN.items():
        y=v.groupby(v.index.year).mean()
        print(f"{k:12s} on {v['1990':'2011'].mean():.2f} 90-11 | {v['2012':'2023'].mean():.2f} 12-23 | 2000-02 {v['2000':'2002'].mean():.2f} 2007-08 {v['2007-07':'2008-12'].mean():.2f} 2022 {v['2022'].mean():.2f} 2025 {v['2025'].mean():.2f}")

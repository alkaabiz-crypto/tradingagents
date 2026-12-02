import pandas as pd, numpy as np, dcad
d=pd.read_pickle('daily.pkl'); vix=d['^VIX'].close
MK={'SPX':d['^GSPC'],'NDX':d['^NDX']}
res={}
for path in ('natural','low_first','high_first'):
    for code,b in dcad.B6.items():
        X=MK[b['mkt']]
        r,R=dcad.replay(X,b,vix,start='1990-01-02',end='2026-11-14',path=path)
        R['date']=pd.DatetimeIndex(R.date); res[(path,code)]=R
pd.to_pickle(res,'oos_res.pkl')
def stats(R,a,b):
    q=R[(R.date>=a)&(R.date<b)]; eq=q.pnl.cumsum(); dd=(eq-eq.cummax()).min() if len(q) else 0
    yrs=q.groupby(q.date.dt.year).pnl.sum(); return len(q),(q.pnl>0).mean(),q.pnl.sum()/max(1,(pd.Timestamp(b)-pd.Timestamp(a)).days/365.25),dd,(yrs<0).sum(),len(yrs)
for path in ('natural','low_first','high_first'):
    print('PATH',path)
    for code in dcad.B6:
        R=res[(path,code)]
        a=stats(R,'1990-01-01','2012-01-01'); b_=stats(R,'2012-01-01','2026-12-01')
        print(f'  {code}: 1990-2011 n={a[0]} win={a[1]:.2f} $/yr={a[2]:.0f} drop={a[3]:.0f} losing yrs {a[4]}/{a[5]} | 2012-26 n={b_[0]} win={b_[1]:.2f} $/yr={b_[2]:.0f} drop={b_[3]:.0f} losing {b_[4]}/{b_[5]}')
    P=pd.concat([res[(path,c)] for c in dcad.B6]).sort_values('date')
    for a_,b2 in (('1990-01-01','2012-01-01'),('2012-01-01','2026-12-01')):
        s=stats(P,a_,b2); print(f'  PLAN {a_[:4]}-{b2[:4]}: $/yr={s[2]:.0f} drop={s[3]:.0f} losing yrs {s[4]}/{s[5]} win={s[1]:.2f}')

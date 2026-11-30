import numpy as np, pandas as pd, lib
from eng2 import run2
FOMC='''2012-01-25 2012-03-13 2012-04-25 2012-06-20 2012-08-01 2012-09-13 2012-10-24 2012-12-12 2013-01-30 2013-03-20 2013-05-01 2013-06-19 2013-07-31 2013-09-18 2013-10-30 2013-12-18
2014-01-29 2014-03-19 2014-04-30 2014-06-18 2014-07-30 2014-09-17 2014-10-29 2014-12-17 2015-01-28 2015-03-18 2015-04-29 2015-06-17 2015-07-29 2015-09-17 2015-10-28 2015-12-16
2016-01-27 2016-03-16 2016-04-27 2016-06-15 2016-07-27 2016-09-21 2016-11-02 2016-12-14 2017-02-01 2017-03-15 2017-05-03 2017-06-14 2017-07-26 2017-09-20 2017-11-01 2017-12-13
2018-01-31 2018-03-21 2018-05-02 2018-06-13 2018-08-01 2018-09-26 2018-11-08 2018-12-19 2019-01-30 2019-03-20 2019-05-01 2019-06-19 2019-07-31 2019-09-18 2019-10-30 2019-12-11
2020-01-29 2020-03-03 2020-03-15 2020-04-29 2020-06-10 2020-07-29 2020-09-16 2020-11-05 2020-12-16 2021-01-27 2021-03-17 2021-04-28 2021-06-16 2021-07-28 2021-09-22 2021-11-03 2021-12-15
2022-01-26 2022-03-16 2022-05-04 2022-06-15 2022-07-27 2022-09-21 2022-11-02 2022-12-14 2023-02-01 2023-03-22 2023-05-03 2023-06-14 2023-07-26 2023-09-20 2023-11-01 2023-12-13
2024-01-31 2024-03-20 2024-05-01 2024-06-12 2024-07-31 2024-09-18 2024-11-07 2024-12-18 2025-01-29 2025-03-19 2025-05-07 2025-06-18 2025-07-30 2025-09-17 2025-10-29 2025-12-10
2026-01-28 2026-03-18 2026-04-29 2026-06-17 2026-07-29 2026-09-16 2026-10-28 2026-12-09'''.split()
X={}
def init(p):
    lib.init(p); M=lib.M
    t=pd.to_datetime(M['t'],unit='m'); ny=t.tz_localize('UTC').tz_convert('America/New_York')
    mm=(ny.hour*60+ny.minute).values; dow=ny.dayofweek.values; dm=ny.day.values; day=ny.tz_localize(None).normalize()
    isf=day.isin(pd.to_datetime(FOMC))
    dd=pd.DataFrame({'d':day,'dow':dow,'dm':dm}).drop_duplicates('d')
    cd=dd[(dd.dm>=10)&dd.dow.isin([1,2,3])].groupby(dd.d.dt.to_period('M')).d.min(); cpi=day.isin(cd)
    nfp=(dow==4)&(dm<=7)
    def win(cond,t0,b,a): return np.asarray(cond)&(mm>=t0-b)&(mm<t0+a)
    X['nblock']=win(isf,840,30,60)|win(nfp,510,30,60)|win(cpi,510,30,60)
    X['nexit']=win(isf,840,5,1)|win(nfp,510,5,1)|win(cpi,510,5,1)
    X['none']=np.zeros(len(t),np.bool_)
    c=pd.Series(M['dC']); d=c.diff(); up=d.clip(lower=0).ewm(alpha=1/14,adjust=False).mean(); dn=(-d.clip(upper=0)).ewm(alpha=1/14,adjust=False).mean(); r14=(100-100/(1+up/dn)).values
    s50=c.rolling(50).mean().values; mid=c.rolling(20).mean().values
    e12=c.ewm(span=12,adjust=False).mean(); e26=c.ewm(span=26,adjust=False).mean(); m=e12-e26; hist=(m-m.ewm(span=9,adjust=False).mean()).values
    atrp=pd.Series(M['atr_d']/M['dC']).rolling(252,min_periods=60).rank(pct=True).values
    cv=c.values; hp=np.r_[np.nan,hist[:-1]]
    X['F']={'none':(np.ones(len(cv),bool),np.ones(len(cv),bool)),
      'rsi50':(r14<50,r14>50),'sma50':(cv>s50,cv<s50),'bollmid':(cv<mid,cv>mid),'macdturn':(hist>hp,hist<hp),'calm':(atrp<0.7,atrp<0.7)}
def dsig(sig,filt,base=None):
    d=lib.daily(sig) if base is None else base.copy(); L,S=X['F'][filt]
    return np.where((d>0)&L,d,np.where((d<0)&S,d,0.0))
def one(cfg,a,b,ext,base=None,cap=3000.0,spmult=1.0,nrec=0):
    # ext = (nextra_override or None, stepabs, trail, tptrail, news, filt)
    sig,dirm,win,step,stepm,nextra,am,tp,stop,exit,addm=cfg
    ne,stepabs,trail,tptr,news,filt=ext
    if ne is not None: nextra=ne; cfg=cfg[:5]+(ne,)+cfg[6:]
    ds=dsig(sig,filt,base)
    s,allow,eL,eS,mh=lib.arrays(cfg,ds)
    sp,sl,cs,L0=lib.COST[lib.P]; rec=np.zeros((max(nrec,1),4)); M=lib.M
    nb=X['nblock'] if news in ('pause','exit') else X['none']; nx=X['nexit'] if news=='exit' else X['none']
    r=run2(M['o'],M['h'],M['l'],M['c'],s,allow,M['trend'],eL,eS,M['atr'],lib.idx(a),lib.idx(b),step,stepm,lib.lots(nextra,am),nextra,tp,stop,mh,cs,sp*spmult,sl,cap,rec,M['scl'],addm,stepabs,trail,tptr,nb,nx)
    return (r,rec[:r[6]]) if nrec else r

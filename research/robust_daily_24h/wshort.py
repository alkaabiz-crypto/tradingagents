import pandas as pd, numpy as np, wsearch as W, wport2 as P2
d=W.d
def sig(X):
    D=X.rename(columns=str.title); h,l,c=D.High,D.Low,D.Close; hh=h.rolling(10).max(); ll=l.rolling(10).min(); wr=(hh-c)/(hh-ll).replace(0,np.nan)*-100
    return np.where(((wr>-20)&(c<c.rolling(200).mean())).fillna(False).values,-1.0,0.0)
allR=[]; per={}
for m in P2.ST:
    X=d[m]; px=X.close.iloc[-1]; lot=0.14*d['^GSPC'].close.iloc[-1]/px; cost=P2.CP[m]/100*px
    for tp in (0.8,):
        b=dict(sig='pre',sigarr=sig(X),dirm='both',win='once',step=1.0,stepm=1.0,ne=0,lots=[lot],tp=tp,stop=3.0,exit='5day',addm=1,spread=cost*0.75,slip=cost*0.25)
        r,R=W.dcad.replay(X,b,W.vix,start=P2.ST[m],end='2026-11-14',path='high_first'); R['date']=pd.DatetimeIndex(R.date); allR.append(R); per[m.strip('^')]=[(W.stats(R,a,e)[2],W.stats(R,a,e)[1]) for a,e in W.ERAS]
A=pd.concat(allR).sort_values('date'); print('short rips in downtrend, 10 indices:',[W.stats(A,a,b) for a,b in W.ERAS]); print(per)

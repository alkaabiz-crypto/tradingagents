import pandas as pd, numpy as np, wsearch as W, wport2 as P2, wtom
d=W.d
for g in [(-1,False,5.0,'sigoff'),(-5,False,5.0,'sigoff')]:
    allR=[]; per={}
    for m in P2.ST:
        X=d[m]; px=X.close.iloc[-1]; lot=0.14*d['^GSPC'].close.iloc[-1]/px; cost=P2.CP[m]/100*px
        r,R=W.dcad.replay(X,wtom.bd(X,*g,lot,cost*0.75,cost*0.25),W.vix,start=P2.ST[m],end='2026-11-14',path='high_first'); R['date']=pd.DatetimeIndex(R.date); allR.append(R)
        per[m]=[W.stats(R,a,b)[2] for a,b in W.ERAS]
    A=pd.concat(allR).sort_values('date'); print(g,'portfolio',[W.stats(A,a,b) for a,b in W.ERAS])
    print('  per market $/yr old/des/new',{k.strip('^'):v for k,v in per.items()})

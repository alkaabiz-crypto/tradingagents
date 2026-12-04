# Round 16: (a) 3-down only when also above 50-day avg; (b) non-US entries conditioned on the prior completed US session (S&P daily return of the last US close before the signal day's close = previous US day, causal). Real min-lot candidate sizing.
import numpy as np, pandas as pd
src=open('r3o.py').read().split("US=['SPXUSD'")[0]; exec(src)
SI=['SPXUSD','NSXUSD','JPXJPY']; OFF=['GRXEUR']
M=build(mins,SI,OFF).reset_index(drop=True); Dd=build(dailies,SI,OFF).reset_index(drop=True)
S=W.d['^GSPC'].close; S.index=pd.DatetimeIndex(S.index).normalize(); us_ret=S.pct_change(); us_ret_prev=us_ret.shift(1)  # value at date d = US return of the previous US day
def tags(T):
    a50=[];usp=[]
    for d,m in zip(pd.DatetimeIndex(T.day).normalize(),T.m):
        X=W.d[MD[m]].close; X.index=pd.DatetimeIndex(X.index).normalize(); s50=X.rolling(50).mean()
        a50.append(bool(X.get(d,np.nan)>s50.get(d,np.nan)))
        # prior completed US session before this market's close on day d: for US markets it's d-1; for Asia/EU the US day before d too
        v=us_ret_prev.reindex([d],method='ffill').iloc[0] if d>=us_ret_prev.index[0] else np.nan; usp.append(v)
    return np.array(a50),np.array(usp)
aM,uM=tags(M); aD,uD=tags(Dd)
nonus=lambda T: ~T.m.isin(['SPXUSD','NSXUSD']).values
report('base',M,Dd)
report('above 50d',M[aM],Dd[aD]); report('below 50d only',M[~aM],Dd[~aD])
report('nonUS: prior US down',M[~nonus(M)|(uM<0)],Dd[~nonus(Dd)|(uD<0)])
report('nonUS: prior US up',M[~nonus(M)|(uM>=0)],Dd[~nonus(Dd)|(uD>=0)])
report('nonUS: US <-1%',M[~nonus(M)|(uM<-0.01)],Dd[~nonus(Dd)|(uD<-0.01)])

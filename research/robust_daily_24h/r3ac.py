# Round 24: add 10 frozen US mega-cap stock CFDs (3-down quick split, $500 per signal = $250 halves, max 2 new stock signals/day in fixed list order, 0.05% cost) to the real min-lot candidate.
import numpy as np, pandas as pd
src=open('r3o.py').read().split("US=['SPXUSD'")[0]; exec(src)
SK=pd.read_pickle('stocks_long.pkl'); L10='AAPL MSFT NVDA AMZN GOOGL META TSLA JPM XOM WMT'.split()
def strades(sym,tp,pl=None):
    X=SK[sym]; X=X[X.index>='1998-01-01']; D=X.rename(columns=str.title); s=sigs.make(('downN',3),D,None)
    if pl is not None:
        up=(D.Close>D.Close.rolling(200).mean()).values; rng=np.random.default_rng(pl); k=int(s.sum()); s=np.zeros(len(s)); s[rng.choice(np.where(up)[0],k,replace=False)]=1
    px=X.close.iloc[-1]; lot=500/px; c=0.0005*px
    b=dict(sig='pre',sigarr=s,dirm='long',win='once',step=1.0,stepm=1.0,ne=0,lots=[lot],tp=tp,stop=3.0,exit='none',addm=1,spread=c*0.75,slip=c*0.25)
    r,R=W.dcad.replay(X,b,W.vix,start='1999-01-01',end='2027-01-01',path='high_first'); R['date']=pd.DatetimeIndex(R.date); R['day']=X.index.values[(R.i0.astype(int)//4).values]; R['m']=sym; return R
def stocks(pl=None):
    A=pd.concat([strades(s,0.3,pl) for s in L10]); B=pd.concat([strades(s,0.8,pl) for s in L10])
    key=A[['day','m']].drop_duplicates().reset_index(drop=True); key['o']=key.m.map({s:i for i,s in enumerate(L10)})
    key=key.sort_values(['day','o']); key['rk']=key.groupby('day').cumcount(); ok=set(map(tuple,key[key.rk<2][['day','m']].values))
    sel=lambda T:T[[(d,m) in ok for d,m in zip(T.day,T.m)]].assign(pnl=lambda x:x.pnl*0.5)
    return pd.concat([sel(A),sel(B)]).sort_values('date')
SI=['SPXUSD','NSXUSD','JPXJPY']; OFF=['GRXEUR']
M=build(mins,SI,OFF); Dd=build(dailies,SI,OFF); S=stocks()
Spre=S[S.date<'2012-01-01']; Spost=S[S.date>='2012-01-01']
def rep2(name,M2,D2):
    a=W.stats(D2,'1999-01-01','2012-01-01'); s=intra.st(M2[['date','pnl']])
    print(f'{name:16s} 1999-2011 {a[2]:+.0f}/yr dd{a[3]:.0f} |',' | '.join(f'{x[2]:+.0f}/yr dd{x[3]:.0f}' for x in s),flush=True)
rep2('candidate',M,Dd)
rep2('stocks only',Spost,Spre)
rep2('cand+stocks',pd.concat([M,Spost]).sort_values('date'),pd.concat([Dd,Spre]).sort_values('date'))
for k in range(3):
    R=stocks(pl=900+k); rep2(' rand stocks',R[R.date>='2012-01-01'],R[R.date<'2012-01-01'])

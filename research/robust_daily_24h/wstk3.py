# Run 2: frozen 3-down quick (TP 0.3 ATR, stop 3 ATR) on 70 US stocks, 0.05% round-trip cost, $1,000 notional.
import numpy as np, pandas as pd, wsearch as W, sigs
S=pd.read_pickle('stocks_long.pkl')
def trades(X,tp,placebo=None,cp=0.0005):
    D=X.rename(columns=str.title); s=sigs.make(('downN',3),D,None)
    if placebo is not None:
        up=(D.Close>D.Close.rolling(200).mean()).values; rng=np.random.default_rng(placebo); k=int(s.sum()); s=np.zeros(len(s)); s[rng.choice(np.where(up)[0],k,replace=False)]=1
    px=X.close.iloc[-1]; lot=1000/px; cost=cp*px
    b=dict(sig='pre',sigarr=s,dirm='long',win='once',step=1.0,stepm=1.0,ne=0,lots=[lot],tp=tp,stop=3.0,exit='none',addm=1,spread=cost*0.75,slip=cost*0.25)
    r,R=W.dcad.replay(X,b,W.vix,start='1990-01-02',end='2027-01-01',path='high_first'); R['date']=pd.DatetimeIndex(R.date); return R
for tp in (0.3,0.8):
    rows=[]
    for s,X in S.items():
        X=X[X.index>='1989-01-01']
        if len(X)<600: continue
        R=trades(X,tp); rr=[trades(X,tp,placebo=60+k) for k in range(5)]
        for a,b in (('1990','2012'),('2012','2024'),('2024','2027')):
            q=R[(R.date>=a)&(R.date<b)]; qr=[x[(x.date>=a)&(x.date<b)].pnl.sum() for x in rr]
            if len(q): rows.append((s,a,len(q),(q.pnl>0).mean(),q.pnl.sum(),np.median(qr)))
    T=pd.DataFrame(rows,columns=['stk','era','n','win','pnl','rnd'])
    for era in ('1990','2012','2024'):
        q=T[T.era==era]; print(f'TP{tp} era {era}+: positive {int((q.pnl>0).sum())}/{len(q)}, beats random {int((q.pnl>q.rnd).sum())}/{len(q)}, median win {q.win.median():.2f}, total ${q.pnl.sum():.0f} vs random ${q.rnd.sum():.0f}',flush=True)

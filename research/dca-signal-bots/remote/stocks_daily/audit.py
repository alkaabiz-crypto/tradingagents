# Audit Yahoo daily vs Nasdaq daily: close-return correlation at lag 0 vs +-1, level ratio, split-date continuity, missing days.
import pandas as pd, numpy as np, sys
T='AAPL MSFT NVDA AMZN GOOGL META TSLA NFLX AMD JPM AVGO COST LLY V XOM'.split()
def load(s):
    Y=pd.read_csv(f'data/{s}_yahoo.csv',index_col=0,parse_dates=True); Y=Y[Y.index<'2026-11-30']  # drop today's partial bar
    N=pd.read_csv(f'data/{s}_nasdaq.csv',index_col=0,parse_dates=True); S=pd.read_csv(f'data/{s}_splits.csv',parse_dates=['date'])
    return Y,N,S
out=[]
for s in T:
    Y,N,S=load(s); j=Y.index.intersection(N.index); ry=Y.Close.pct_change(); rn=N.Close.pct_change()
    a=pd.concat([ry,rn],axis=1,keys=['y','n']).loc[j].dropna()
    c0=a.y.corr(a.n); cp=a.y.corr(a.n.shift(1)); cm=a.y.corr(a.n.shift(-1))
    ratio=(N.Close.loc[j]/Y.Close.loc[j]); rmed=ratio.median(); rmax=(ratio/rmed-1).abs().max()
    hl=((Y.High<Y[['Open','Close']].max(axis=1)-1e-6)|(Y.Low>Y[['Open','Close']].min(axis=1)+1e-6)).sum()
    # split continuity: no |return| > 25% on any split date in either source (unadjusted split would show ~ -50%..-95%)
    bad=[]
    for d,r in S[['date','ratio']].values:
        for nm,X in (('yahoo',Y),('nasdaq',N)):
            if d in X.index and X.index[0]<d:
                i=X.index.get_loc(d); rr=X.Close.iloc[i]/X.Close.iloc[i-1]-1
                if abs(rr)>0.25: bad.append(f'{nm}:{pd.Timestamp(d).date()}:{rr:.0%}')
    big=a[(a.y-a.n).abs()>0.05]
    miss=len(N.index[(N.index>=Y.index[0])].difference(Y.index)); missy=len(Y.index[Y.index>=N.index[0]].difference(N.index))
    ext=(ry.abs()>0.4).sum()
    ok=c0>0.99 and c0>max(cp,cm)+0.5 and not bad and rmax<0.02 and len(big)==0
    out.append(dict(ticker=s,yahoo_days=len(Y),yahoo_start=Y.index[0].date(),overlap=len(a),overlap_start=j[0].date(),corr0=round(c0,5),corr_m1=round(cm,3),corr_p1=round(cp,3),
        nasdaq_over_yahoo_med=round(rmed,4),max_level_dev=round(rmax,4),days_ret_diff_gt5pct=len(big),split_dates=';'.join(f'{pd.Timestamp(d).date()}x{r:g}' for d,r in S.values),
        split_jumps=';'.join(bad),yahoo_abs_ret_gt40pct=int(ext),nasdaq_only_days=miss,yahoo_only_days=missy,bad_hl_rows=int(hl),PASS=ok))
O=pd.DataFrame(out); O.to_csv('res/audit.csv',index=False); print(O.to_string())

import pandas as pd, numpy as np, dcad, itertools, sys
d=pd.read_pickle('daily.pkl'); vix=d['^VIX'].close
MK={'SPX':d['^GSPC'],'NDX':d['^NDX']}
def plan(guard,mk=MK,path='natural',start='1990-01-02',end='2026-11-14',lotfn=None,spfn=None,cs=1.0):
    out=[]
    for code,b in dcad.B6.items():
        X=mk[b['mkt']]; bb=dict(b); lm=1.0
        if lotfn: lm,bb['spmult']=lotfn(b)
        r,R=dcad.replay(X,bb,vix,lotmult=lm,start=start,end=end,path=path,guard=guard,cs=cs)
        R['date']=pd.DatetimeIndex(R.date); R['open']=X.index.values[(R.i0.astype(int)//4)]; out.append(R.assign(bot=code))
    P=pd.concat(out).sort_values('date').reset_index(drop=True)
    if guard and guard.get('pause'):
        lim,days=guard['pause']; keep=[]; eq=0; peak=0; until=pd.Timestamp('1900-01-01')
        P=P.sort_values('open').reset_index(drop=True); closed=[]  # (close date, pnl)
        for i,row in P.iterrows():
            # realise baskets closed before this open
            for c in [c for c in closed if c[0]<=row.open]: eq+=c[1]; peak=max(peak,eq); closed.remove(c)
            if peak-eq>=lim and until<row.open: until=row.open+pd.Timedelta(days=days); peak=eq
            if row.open<until: continue
            keep.append(i); closed.append((row.date,row.pnl))
        P=P.loc[keep].sort_values('date')
    return P
def st(P,a,b):
    q=P[(P.date>=a)&(P.date<b)]; eq=q.pnl.cumsum(); dd=(eq-eq.cummax()).min() if len(q) else 0
    ys=q.groupby(q.date.dt.year).pnl.sum(); yrs=(pd.Timestamp(b)-pd.Timestamp(a)).days/365.25
    return dict(n=len(q),win=round((q.pnl>0).mean(),3),per_yr=round(q.pnl.sum()/yrs),drop=round(dd),losing=f'{(ys<0).sum()}/{len(ys)}')
if __name__=='__main__':
    rows=[]
    for vc,sl,na,pa in itertools.product([None,25,30],[False,True],[None,25],[None,(300,20),(300,60)]):
        g=dict(vixcap=vc,slope=sl,noadd_vix=na,pause=pa)
        for path in ('natural','low_first','high_first'):
            P=plan(g,path=path,start='2012-01-03',end='2024-01-01'); s=st(P,'2012-01-01','2024-01-01')
            rows.append(dict(vixcap=vc,slope=sl,noadd=na,pause=str(pa),path=path,**s))
    R=pd.DataFrame(rows); R.to_csv('guard_design_2012_2023.csv',index=False)
    W=R.groupby(['vixcap','slope','noadd','pause'],dropna=False).agg(per_yr=('per_yr','mean'),worst_drop=('drop','min')).reset_index()
    W['ratio']=W.per_yr/(-W.worst_drop); print(W.sort_values('ratio',ascending=False).to_string())

import pandas as pd, numpy as np, guard as G
d=G.d
GS={'none':None,'frozen':dict(slope=True,noadd_vix=25,pause=(300,60))}
orig={'SPX':d['^GSPC'],'NDX':d['^NDX']}
def mk_for(T): return {'SPX':T,'NDX':T}
def lotfn_for(T,cs):
    def f(b):
        Po=orig[b['mkt']].close.iloc[-1]; Pt=T.close.iloc[-1]; return Po/Pt/cs, Pt/Po
    return f
res={}
if __name__=="__main__":
 for gname,g in GS.items():
    for path in ('natural','low_first','high_first'):
        P=G.plan(g,path=path); res[(gname,path,'home')]=P
        for tn,(T,st,cs) in {'US30':(d['^DJI'],'1993-01-01',1.0),'Russell':(d['^RUT'],'1990-01-01',1.0),'DAX':(d['^GDAXI'],'1994-01-01',1.16)}.items():
            res[(gname,path,tn)]=G.plan(g,mk=mk_for(T),path=path,start=st,lotfn=lotfn_for(T,cs),cs=cs)
 pd.to_pickle(res,'guard_res.pkl')
 for gname in GS:
     print('=== guard',gname)
     for path in ('natural','low_first','high_first'):
         P=res[(gname,path,'home')]
         a=G.st(P,'1990-01-01','2012-01-01'); b=G.st(P,'2012-01-01','2024-01-01'); c=G.st(P,'2024-01-01','2026-12-01')
         y=P.groupby(P.date.dt.year).pnl.sum()
         print(f' {path}: 1990-2011 {a} | 2012-23 {b} | 2024-26 {c} | 2008 {y.get(2008,0):.0f} 2022 {y.get(2022,0):.0f}')
         for tn in ('US30','Russell','DAX'):
             Q=res[(gname,path,tn)]; s=G.st(Q,'1990-01-01','2026-12-01'); print(f'    {tn}: {s}')

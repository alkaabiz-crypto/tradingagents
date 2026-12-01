import pandas as pd, numpy as np, sys, wsearch as W
from multiprocessing import Pool
d=W.d
OTH={'^NDX':'1990-01-02','^DJI':'1993-01-04','^RUT':'1990-01-02','^GDAXI':'1995-01-02','^FTSE':'1993-01-04','^N225':'1990-01-04',
     '^FCHI':'1992-01-02','^AXJO':'2005-01-03','^HSI':'2004-01-02','^STOXX50E':'2008-04-01'}
def table(res):
    rows=[]
    for i,o in res.items():
        if isinstance(o,str): continue
        rows.append(dict(i=i,cfg=W.GRID[i],**{f'{k}_{e}':f(o,j) for e,j in (('old',0),('des',1),('new',2)) for k,f in
             (('n',lambda o,j:o[0][j][0]),('win',lambda o,j:min(p[j][1] for p in o)),('py',lambda o,j:min(p[j][2] for p in o)),('dd',lambda o,j:min(p[j][3] for p in o)))}))
    return pd.DataFrame(rows)
def design_pass(T): return T[(T.py_des>0)&(T.dd_des>=-300)&(T.win_des>=0.8)&(T.n_des>=100)]
def other(i,placebo=None):
    cfg=W.GRID[i]; out={}
    for m,st in OTH.items():
        X=d[m]; ratio=d['^GSPC'].close.iloc[-1]/X.close.iloc[-1]   # same $ notional as 0.14 US500 lot, cost scaled by price
        D=X.rename(columns=str.title); b=W.bdict(*cfg,X,lot=0.14*ratio,spread=0.40/ratio,slip=0.10/ratio)
        if placebo is not None: b['placebo']=placebo
        res=[]
        for p in ('natural','high_first'):
            r,R=W.dcad.replay(X,b,W.vix,start=st,end='2026-11-14',path=p); R['date']=pd.DatetimeIndex(R.date); res.append(W.stats(R,st,'2026-12-01'))
        out[m]=(min(x[2] for x in res),min(x[3] for x in res),res[0][0])
    return i,out
if __name__=='__main__':
    T=table(pd.read_pickle('wsearch_res.pkl')); P=design_pass(T); print('configs',len(T),'design passers',len(P))
    P=P.assign(old_ok=(P.py_old>0)&(P.dd_old>=-300),new_ok=P.py_new>0); print('of which 1990-2011 ok',P.old_ok.sum(),'2024+ ok',P.new_ok.sum(),'both',(P.old_ok&P.new_ok).sum())
    T.to_pickle('wsearch_table.pkl')

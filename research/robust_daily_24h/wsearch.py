import pandas as pd, numpy as np, itertools, sys, dcad, sigs, guard as G
from multiprocessing import Pool
d=pd.read_pickle('daily2.pkl'); vix=d['^VIX'].close
ERAS=[('1990-01-01','2012-01-01'),('2012-01-01','2024-01-01'),('2024-01-01','2026-12-01')]
GRID=list(itertools.product(sigs.SPECS,[None,'calm'],[0.15,0.3,0.5,0.8],[0.0,1.5,3.0],['sigoff','5day','none'],['once','day']))
def bdict(spec,filt,tp,stop,ex,win,X,lot=0.14,spread=0.40,slip=0.10):
    D=X.rename(columns=str.title)
    return dict(sig='pre',sigarr=sigs.make(spec,D,filt),dirm='long',win=win,step=1.0,stepm=1.0,ne=0,lots=[lot],tp=tp,stop=stop,exit=ex,addm=1,spread=spread,slip=slip)
def stats(R,a,b):
    q=R[(R.date>=a)&(R.date<b)]; 
    if len(q)==0: return (0,0,0.0,0)
    eq=q.pnl.cumsum(); dd=(eq-eq.cummax()).min(); yrs=(pd.Timestamp(b)-pd.Timestamp(a)).days/365.25
    return (len(q),round(float((q.pnl>0).mean()),3),round(q.pnl.sum()/yrs,1),round(float(min(dd,0)),1))
def one(cfg,X=None,start='1990-01-02',placebo=None):
    X=d['^GSPC'] if X is None else X
    b=bdict(*cfg,X); 
    if placebo is not None: b['placebo']=placebo
    out=[]
    for p in ('natural','low_first','high_first'):
        r,R=dcad.replay(X,b,vix,start=start,end='2026-11-14',path=p); R['date']=pd.DatetimeIndex(R.date)
        out.append([stats(R,a,e) for a,e in ERAS])
    return out
def job(i): 
    try: return i,one(GRID[i])
    except Exception as e: return i,str(e)
if __name__=='__main__':
    print(len(GRID)); res={}
    with Pool(4) as P:
        for k,(i,o) in enumerate(P.imap_unordered(job,range(len(GRID)),chunksize=20)):
            res[i]=o
            if k%500==0: print(k,flush=True); pd.to_pickle(res,'wsearch_res.pkl')
    pd.to_pickle(res,'wsearch_res.pkl'); print('done')

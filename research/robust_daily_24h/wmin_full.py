import numpy as np, pandas as pd, wmin_grid as G, wsearch as W
from multiprocessing import Pool
def st3(R):
    o=[]
    for a,b,y in (('2012','2020',8.0),('2020','2024',4.0),('2024','2027',2.9)):
        q=R[(R.date>=a)&(R.date<b)]; eq=q.pnl.cumsum(); o.append((len(q),round(float((q.pnl>0).mean()) if len(q) else 0,3),round(q.pnl.sum()/y,1),round(float((eq-eq.cummax()).min()) if len(q) else 0,1)))
    return o
def job(i):
    cfg=W.GRID[i]
    if cfg[4]=='none' and cfg[3]==0: return i,None
    try: return i,{p:st3(G.run(cfg,p)) for p in G.MK}
    except Exception as e: return i,str(e)
if __name__=='__main__':
    res={}
    with Pool(4) as pool:
        for k,(i,o) in enumerate(pool.imap_unordered(job,range(len(W.GRID)),chunksize=10)):
            res[i]=o
            if k%500==0: print(k,flush=True); pd.to_pickle(res,'wmin_full.pkl')
    pd.to_pickle(res,'wmin_full.pkl'); print('done')

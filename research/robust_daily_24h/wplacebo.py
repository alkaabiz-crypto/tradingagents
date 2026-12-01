import pandas as pd, numpy as np, wsearch as W, wstage2 as S
from multiprocessing import Pool
T=pd.read_pickle('wsearch_table.pkl'); T=T[~T.cfg.map(lambda c:c[4]=='none' and c[3]==0)]
P=S.design_pass(T); OK=P[(P.py_old>0)&(P.dd_old>=-300)&(P.py_new>0)]
def job(i): return i,W.one(W.GRID[i],placebo=1000+i)
if __name__=='__main__':
    with Pool(4) as pool: res=dict(pool.map(job,list(OK.i),chunksize=10))
    pd.to_pickle(res,'wplacebo_res.pkl')
    R=S.table(res); R=R.set_index('i'); O=OK.set_index('i')
    passp=(R.py_des>0)&(R.dd_des>=-300)&(R.win_des>=0.8)&(R.n_des>=100)&(R.py_old>0)&(R.dd_old>=-300)&(R.py_new>0)
    print('random-day versions of the',len(O),'real passers: pass full SPX chain',passp.mean().round(3))
    for e in ('des','old','new'): print(e,'real py median',O[f'py_{e}'].median(),'random',R[f'py_{e}'].median(),'real beats random share',(O[f'py_{e}']>R[f'py_{e}']).mean().round(3))

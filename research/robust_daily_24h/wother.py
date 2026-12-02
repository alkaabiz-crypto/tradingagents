import pandas as pd, wstage2 as S, wplacebo as WP
from multiprocessing import Pool
def job(i): return S.other(i)
def pjob(i): return S.other(i,placebo=2000+i)
if __name__=='__main__':
    ids=list(WP.OK.i)
    with Pool(4) as pool: res=dict(pool.map(job,ids,chunksize=5))
    pd.to_pickle(res,'wother_res.pkl'); print('real done',flush=True)
    with Pool(4) as pool: pres=dict(pool.map(pjob,ids[::4],chunksize=5))
    pd.to_pickle(pres,'wother_placebo.pkl'); print('done')

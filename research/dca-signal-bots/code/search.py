import numpy as np,pandas as pd,sys,lib
from multiprocessing import Pool
PRE0={'BTC':'2019-08-01','ETH':'2019-08-01','BTC_1h':'2019-08-01','BTC_4h':'2019-08-01','ETH_1h':'2019-08-01','ETH_4h':'2019-08-01'}
def job(cfg):
    a=PRE0.get(lib.P,'2012-01-01')
    p=lib.one(cfg,a,{'GRXEUR':'2020-06-01'}.get(lib.P,'2024-01-01')); q=lib.one(cfg,'2024-01-01','2026-12-01')
    return cfg+(p[0],p[1],p[2],p[3],p[4],q[0],q[1],q[2],q[3],q[4])
COLS='sig dirm win step stepm nextra am tp stop exit addm pre_pnl pre_dd pre_n pre_w pre_blown post_pnl post_dd post_n post_w post_blown'.split()
if __name__=='__main__':
    p=sys.argv[1]; N=int(sys.argv[2]); rng=np.random.default_rng(7)
    cfgs=set()
    SL=lib.SIGS+lib.NEW if (len(sys.argv)<4 or sys.argv[3]=='all') else ({'new':lib.NEW,'cal':lib.CAL,'gap':lib.GAP,'tf':lib.TF}[sys.argv[3]] if sys.argv[3] in ('new','cal','gap','tf') else sys.argv[3].split(','))
    for s in SL:
        k=0
        while k<N:
            c=(s,)+tuple(v[rng.integers(len(v))] for v in lib.GRID.values())
            if c[5]==0: c=c[:3]+(1.0,1.0,0,1.0)+c[7:]
            if c not in cfgs: cfgs.add(c); k+=1
    with Pool(4,initializer=lib.init,initargs=(p,)) as pool: rows=pool.map(job,sorted(cfgs),chunksize=16)
    D=pd.DataFrame(rows,columns=COLS); TAG='' if len(sys.argv)<5 else sys.argv[4]
    D.to_csv(f'res/search_{p}{TAG}.csv',index=False)
    ok=(D.pre_pnl>0)&(D.pre_dd<=300)&(D.pre_blown==0)&(D.pre_n>=30)&(D.pre_w>=0.6*D.pre_n)
    ok2=ok&(D.post_pnl>0)&(D.post_dd<=300)&(D.post_blown==0)
    print(p,len(D),'pre pass',ok.sum(),'also post',ok2.sum(),'rankcorr',round(D.pre_pnl.rank().corr(D.post_pnl.rank()),2),flush=True)
    print(D[ok2].groupby('sig').size().to_dict(),flush=True)

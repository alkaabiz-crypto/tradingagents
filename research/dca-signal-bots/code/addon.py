import numpy as np,pandas as pd,sys,itertools,lib,lib2
from multiprocessing import Pool
P=sys.argv[1]; CFG=eval(sys.argv[2]); TAG=sys.argv[3]
PTS={'NSXUSD':[0,30,60,100,150],'SPXUSD':[0,8,15,25,40]}[P]
GR=dict(ne=[None,4,5,6,8],stepabs=PTS,trail=[0,1.0,1.5,2.5],tptr=[0,0.03,0.05,0.1],news=['none','pause','exit'],filt=['none','rsi50','sma50','bollmid','macdturn','calm'])
PER=[('2012-01-01','2024-01-01'),('2024-01-01','2026-12-01')]
def init(): lib2.init(P)
def job(ext):
    r=[lib2.one(CFG,a,b,ext) for a,b in PER]
    return ext+(r[0][0],r[0][1],r[0][2],r[0][3],r[1][0],r[1][1],r[1][2],r[1][3])
if __name__=='__main__':
    E=list(itertools.product(*GR.values()))
    with Pool(4,initializer=init) as pool: rows=pool.map(job,E,chunksize=16)
    D=pd.DataFrame(rows,columns=list(GR)+'pre_pnl pre_dd pre_n pre_w post_pnl post_dd post_n post_w'.split())
    D.to_csv(f'res/addon_{TAG}.csv',index=False)
    b=D[(D['ne'].isna())&(D.stepabs==0)&(D.trail==0)&(D.tptr==0)&(D.news=='none')&(D.filt=='none')].iloc[0]
    ok=(D.pre_pnl>b.pre_pnl)&(D.post_pnl>b.post_pnl)&(D.pre_dd<=300)&(D.post_dd<=300)
    print(TAG,'base',round(b.pre_pnl),round(b.pre_dd),round(b.post_pnl),round(b.post_dd),'| better both periods:',ok.sum(),'of',len(D),flush=True)
    for k in GR: print(' ',k,D[ok].groupby(k,dropna=False).size().to_dict())
    print(D[ok].sort_values('post_pnl',ascending=False).head(15).round(0).to_string())

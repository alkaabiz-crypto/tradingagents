# Honesty check of the selection process: pick %R calm configs on 2012-2019 only, look at 2020-2026.
import numpy as np, pandas as pd, sys, quickopt as wropt
from multiprocessing import Pool
P=sys.argv[1]
def job(c):
    p=wropt.run(c,'2012-01-01','2020-01-01'); q=wropt.run(c,'2020-01-01','2026-12-01')
    return dict(c,a_pnl=p[0],a_dd=p[1],a_n=p[2],a_w=p[3],b_pnl=q[0],b_dd=q[1])
if __name__=='__main__':
    D=pd.read_csv(f'res/quick_{P}{__import__('os').environ.get('TAG','')}.csv'); keys=list(wropt.G); C=[{k:(r[k].item() if hasattr(r[k],'item') else r[k]) for k in keys} for _,r in D.iterrows()]
    with Pool(3,initializer=wropt.init) as pool: R=pd.DataFrame(pool.map(job,C,chunksize=16))
    ok=(R.a_pnl>0)&(R.a_dd<=300)&(R.a_n>=20)&(R.a_w>=0.6*R.a_n); R['sc']=R.a_pnl/R.a_dd.clip(lower=100)
    top=R[ok].sort_values('sc',ascending=False).head(20)
    print(P,'picked-on-2012-19 top20: 2020-26 pnl median',round(top.b_pnl.median()),'min',round(top.b_pnl.min()),'share dd<=300',round((top.b_dd<=300).mean(),2),
          '| all configs median',round(R.b_pnl.median()),'| calm share in top20',round((top.filt=='calm').mean(),2),flush=True)
    print(top[['n','thr','dirm','filt','a_pnl','a_dd','b_pnl','b_dd']].round(0).to_string(),flush=True)

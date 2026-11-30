import numpy as np,pandas as pd,sys,lib
from multiprocessing import Pool
PRE0={'BTC':'2019-08-01','ETH':'2019-08-01','BTC_1h':'2019-08-01','BTC_4h':'2019-08-01','ETH_1h':'2019-08-01','ETH_4h':'2019-08-01'}
def cfgt(r):
    c=tuple(r[k] for k in 'sig dirm win step stepm nextra am tp stop exit addm'.split())
    return (c[0],c[1],c[2],float(c[3]),float(c[4]),int(c[5]),float(c[6]),float(c[7]),float(c[8]),c[9],int(c[10]))
def ok(r): return r[0]>0 and r[1]<=300 and not r[4]
def neigh(cfg):
    out=[]; keys=list(lib.GRID.keys())
    for j,k in enumerate(keys):
        v=lib.GRID[k]
        if k in ('dirm','win','exit'): continue
        i=v.index(cfg[j+1])
        for di in (-1,1):
            if 0<=i+di<len(v): c=list(cfg); c[j+1]=v[i+di]; out.append(tuple(c))
    return out
def val(cfg):
    a=PRE0.get(lib.P,'2012-01-01'); pe={'GRXEUR':'2020-06-01'}.get(lib.P,'2024-01-01'); per=[(a,pe),('2024-01-01','2026-12-01')]
    res={'cfg':cfg}
    for nm,(x,y) in zip(['pre','post'],per):
        r=lib.one(cfg,x,y); res[nm]=r
        co=np.array([lib.one(cfg,x,y,dsig=lib.coin_d(cfg[0],s),cap=1e6)[0] for s in range(8)])
        ra=np.array([lib.one(cfg,x,y,dsig=lib.rand_d(cfg[0],s),cap=1e6)[0] for s in range(8)])
        res[nm+'_coin']=(co.mean(),co.std()); res[nm+'_rand']=(ra.mean(),ra.std())
        res[nm+'_sp15']=lib.one(cfg,x,y,spmult=1.5)[0]
        res[nm+'_beat']=bool(r[0]>co.mean()+2*co.std() and r[0]>ra.mean()+2*ra.std())
    rng=np.random.default_rng(3); W=[w for w in pd.date_range(a,'2026-11-02',freq='W-MON') if not (pd.Timestamp(pe)<=w<pd.Timestamp('2024-01-01'))]; wk=[]
    for w in W:
        st=w+pd.Timedelta(hours=int(rng.integers(0,72)))
        r=lib.one(cfg,str(st)[:16],str(st+pd.Timedelta(days=7))[:16],cap=3000)
        wk.append((w<pd.Timestamp('2024-01-01'),r[0],r[1]))
    wk=np.array(wk); res['wk']={}
    for nm,m in [('pre',wk[:,0]==1),('post',wk[:,0]==0)]:
        z=wk[m]; res['wk'][nm]=((z[:,1]>0).mean()*100,z[:,1].mean(),z[:,1].min(),(z[:,2]>300).mean()*100)
    nb=neigh(cfg); res['neigh']=(sum(ok(lib.one(c,*per[0])) for c in nb),len(nb))
    return res
if __name__=='__main__':
    p=sys.argv[1]; K=int(sys.argv[2]) if len(sys.argv)>2 else 3
    D=pd.read_csv(f'res/search_{p}'+(sys.argv[5] if len(sys.argv)>5 else '')+'.csv')
    if len(sys.argv)>3: D=D[D.sig.isin(sys.argv[3].split(','))]
    tag=sys.argv[4] if len(sys.argv)>4 else ''
    m=(D.pre_pnl>0)&(D.pre_dd<=300)&(D.pre_blown==0)&(D.pre_n>=30)&(D.pre_w>=0.6*D.pre_n)
    C=D[m].assign(sc=lambda x:x.pre_pnl/x.pre_dd.clip(lower=50)).sort_values('sc',ascending=False).groupby('sig').head(K)
    cfgs=[cfgt(r) for _,r in C.iterrows()]
    with Pool(4,initializer=lib.init,initargs=(p,)) as pool: R=pool.map(val,cfgs,chunksize=1)
    
    rows=[]
    for r in R:
        c=r['cfg']; f=lambda k:r[k]
        full=(ok(r['pre']) and ok(r['post']) and r['pre_beat'] and r['post_beat'] and r['pre_sp15']>0 and r['post_sp15']>0
              and r['wk']['pre'][3]==0 and r['wk']['post'][3]==0 and r['neigh'][0]>=r['neigh'][1]/2
              and r['pre'][3]>=0.6*r['pre'][2] and r['post'][3]>=0.6*max(r['post'][2],1))
        rows.append(dict(cfg=c,PASS=full,pre_pnl=r['pre'][0],pre_dd=r['pre'][1],pre_n=r['pre'][2],pre_wr=r['pre'][3]/max(r['pre'][2],1),
            post_pnl=r['post'][0],post_dd=r['post'][1],post_n=r['post'][2],post_wr=r['post'][3]/max(r['post'][2],1),
            pre_coin='%.0f±%.0f'%r['pre_coin'],pre_rand='%.0f±%.0f'%r['pre_rand'],post_coin='%.0f±%.0f'%r['post_coin'],post_rand='%.0f±%.0f'%r['post_rand'],
            beat=(r['pre_beat'],r['post_beat']),sp15=(round(r['pre_sp15']),round(r['post_sp15'])),
            wk_pre='%.0f%% %.1f %.0f %.1f'%r['wk']['pre'],wk_post='%.0f%% %.1f %.0f %.1f'%r['wk']['post'],neigh='%d/%d'%r['neigh']))
    O=pd.DataFrame(rows); O.to_csv(f'res/val_{p}{tag}.csv',index=False)
    pd.set_option('display.width',400); pd.set_option('display.max_columns',30); pd.set_option('display.max_colwidth',80)
    print(p,'validated',len(O),'PASS',int(O.PASS.sum())); print(O.round(1).to_string())

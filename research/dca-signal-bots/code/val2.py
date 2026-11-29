import numpy as np,pandas as pd,sys,lib,lib2
p=sys.argv[1]; cfg=eval(sys.argv[2]); exts=eval(sys.argv[3]); lib2.init(p)
PER=[('2012-01-01','2024-01-01'),('2024-01-01','2026-12-01')]
for ext in exts:
    out=[]
    for a,b in PER:
        r=lib2.one(cfg,a,b,ext); co=np.array([lib2.one(cfg,a,b,ext,base=lib.coin_d(cfg[0],s),cap=1e6)[0] for s in range(8)])
        ra=np.array([lib2.one(cfg,a,b,ext,base=lib.rand_d(cfg[0],s),cap=1e6)[0] for s in range(8)])
        out.append('pnl %.0f dd %.0f n %d win %.0f%% | coin %.0f±%.0f rand %.0f±%.0f beat %s'%(r[0],r[1],r[2],100*r[3]/max(r[2],1),co.mean(),co.std(),ra.mean(),ra.std(),r[0]>co.mean()+2*co.std() and r[0]>ra.mean()+2*ra.std()))
    rng=np.random.default_rng(5); o=[]
    for k in range(60):
        st=pd.Timestamp('2012-01-01')+pd.Timedelta(minutes=int(rng.integers(0,int((pd.Timestamp('2025-11-01')-pd.Timestamp('2012-01-01')).total_seconds()/60))))
        o.append(lib2.one(cfg,str(st)[:16],str(st+pd.Timedelta(days=365))[:16],ext,cap=1000)[:2])
    o=np.array(o)
    print(ext,'\n  PRE ',out[0],'\n  POST',out[1],'\n  1yr random: green %.0f%% median %.0f worst %.0f maxdrop %.0f'%((o[:,0]>0).mean()*100,np.median(o[:,0]),o[:,0].min(),o[:,1].max()),flush=True)

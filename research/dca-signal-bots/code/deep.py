import numpy as np,pandas as pd,sys,lib
p=sys.argv[1]; cfg=eval(sys.argv[2]); lib.init(p)
a0={'BTC':'2019-08-01'}.get(p,'2012-01-01')
(r,rec)=lib.one(cfg,a0,'2026-12-01',nrec=20000)
R=pd.DataFrame(rec,columns=['i0','i1','pnl','orders']); t=lib.M['t']
R['t0']=pd.to_datetime(t[R.i0.astype(int)],unit='m'); R['t1']=pd.to_datetime(t[R.i1.astype(int)],unit='m')
R['hold_h']=(R.t1-R.t0).dt.total_seconds()/3600
print('full',np.round(r[:5],1)); print('baskets',len(R),'win%',round((R.pnl>0).mean()*100,1),'avg win',round(R.pnl[R.pnl>0].mean(),2),'avg loss',round(R.pnl[R.pnl<=0].mean(),2),'worst',round(R.pnl.min(),1),'median hold h',round(R.hold_h.median(),1),'p90 hold h',round(R.hold_h.quantile(.9),1))
print('orders used',R.orders.value_counts().sort_index().to_dict())
y=R.groupby(R.t1.dt.year).pnl.agg(['sum','count',lambda x:(x>0).mean()]).round(1); print(y.T.to_string())
for sm in (1.5,2.0,3.0):
    print('spread x',sm,[round(lib.one(cfg,a,b,spmult=sm)[0]) for a,b in [(a0,'2024-01-01'),('2024-01-01','2026-12-01')]])
rng=np.random.default_rng(5); out=[]
for k in range(60):
    st=pd.Timestamp(a0)+pd.Timedelta(minutes=int(rng.integers(0,int((pd.Timestamp('2025-11-01')-pd.Timestamp(a0)).total_seconds()/60))))
    x=lib.one(cfg,str(st)[:16],str(st+pd.Timedelta(days=365))[:16],cap=1000); out.append(x[:2])
o=np.array(out); print('random 1-yr starts: green %.0f%% median %.0f worst %.0f, drop>300 %.0f%% max drop %.0f'%((o[:,0]>0).mean()*100,np.median(o[:,0]),o[:,0].min(),(o[:,1]>300).mean()*100,o[:,1].max()))
c2=list(cfg); 
for nm,a,b in [('2x lots',None,None)]:
    L=lib.lots; lib.lots=lambda n,am: L(n,am)*2
    print('2x lots pre/post',[np.round(lib.one(cfg,a,b)[:2]) for a,b in [(a0,'2024-01-01'),('2024-01-01','2026-12-01')]]); lib.lots=L
R.to_csv(f'res/trades_{p}.csv',index=False)

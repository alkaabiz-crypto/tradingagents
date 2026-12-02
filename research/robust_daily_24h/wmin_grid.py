import numpy as np, pandas as pd, sys, sigs, wsearch as W
from multiprocessing import Pool
sys.path.insert(0,'/home/user/hd/new'); from eng2 import run2
MK={'SPXUSD':(1,0.5),'NSXUSD':(1,1.42),'GRXEUR':(1.16,2.0),'UKXGBP':(1.33,1.5),'JPXJPY':(1/155,12),'FRXEUR':(1.16,1.8),'AUXAUD':(0.65,2.0),'HKXHKD':(0.128,9)}
Z={}
def load(p):
    if p not in Z:
        import os; f=f'/home/user/hd/new/m_{p}.npz'; f=f if os.path.exists(f) else f'/home/user/hd/m_{p}.npz'
        z=dict(np.load(f)); D=pd.DataFrame({'High':z['dH'],'Low':z['dL'],'Close':z['dC']},index=pd.to_datetime(z['dates'],unit='D'))
        Z[p]=(z,D)
    return Z[p]
def run(cfg,p,placebo=None):
    spec,filt,tp,stop,ex,win=cfg; z,D=load(p); fx,cost=MK[p]
    sd=sigs.make(spec,D,filt)
    if placebo is not None:
        up=(D.Close>D.Close.rolling(200).mean()).values; rng=np.random.default_rng(placebo); k=int(sd.sum()); sd=np.zeros(len(sd)); sd[rng.choice(np.where(up)[0],k,replace=False)]=1
    di=z['di']; ok=di>=0; dic=np.clip(di,0,None); since=z['since']
    s=np.where(ok,sd[dic],0).astype(float); allow=ok&(since<5) if win=='once' else ok.copy()
    dec0=ok&(since==0); zz=np.zeros(len(s),np.bool_)
    eL=dec0&z['exL_d'][dic] if ex=='sigoff' else zz
    mh=7200 if ex=='5day' else 0
    lot=1000/(z['c'][-1]*fx); scl=z['c'][-1]/z['c']; rec=np.zeros((20000,4)); L=np.zeros(12); L[0]=lot
    r=run2(z['o'],z['h'],z['l'],z['c'],s,allow,z['trend'],eL,zz,z['atr'],0,len(s),1.0,1.0,L,0,tp,stop,mh,fx,cost*0.75,cost*0.25,100000.0,rec,scl,1,0.0,0.0,0.0,zz,zz)
    R=pd.DataFrame(rec[:r[6]],columns=['i0','i1','pnl','k']); R['date']=pd.to_datetime(z['t'][R.i1.astype(int)],unit='m')
    return R
def st(R):
    o=[]
    for a,b,y in (('2012','2024',12.0),('2024','2027',2.9)):
        q=R[(R.date>=a)&(R.date<b)]; eq=q.pnl.cumsum(); o+= [len(q),round(float((q.pnl>0).mean()) if len(q) else 0,3),round(q.pnl.sum()/y,1),round(float((eq-eq.cummax()).min()) if len(q) else 0,1)]
    return o
def job(args):
    i,p,pl=args
    try: return (i,p,pl),st(run(W.GRID[i],p,pl))
    except Exception as e: return (i,p,pl),str(e)
if __name__=='__main__':
    import wplacebo as WP
    ids=list(WP.OK.i); jobs=[(i,p,None) for i in ids for p in MK]+[(i,p,7) for i in ids[::5] for p in MK]
    print(len(jobs),flush=True); res={}
    with Pool(4,initializer=lambda:[load(p) for p in MK]) as pool:
        for k,(key,o) in enumerate(pool.imap_unordered(job,jobs,chunksize=8)):
            res[key]=o
            if k%1000==0: print(k,flush=True); pd.to_pickle(res,'wmin_grid.pkl')
    pd.to_pickle(res,'wmin_grid.pkl'); print('done')

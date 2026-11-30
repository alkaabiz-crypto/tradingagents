# Validate top %R re-opt configs: baselines, spread, weekly random windows, neighbours, 1-yr random starts, yearly table.
import numpy as np, pandas as pd, sys, lib, lib2, quickopt as wropt
from multiprocessing import Pool
P=sys.argv[1]; K=int(sys.argv[2]); wropt.P=P
G=wropt.G; keys=list(G)
def R(c,a,b,base=None,cap=3000.0,sp=1.0):
    cfg=('wr2',c['dirm'],c['win'],c['step'],c['stepm'],c['ne'],c['am'],c['tp'],c['stop'],c['exit'],c['addm'])
    b0=wropt.SIG[(c['n'],c['thr'])] if base is None else base
    return lib2.one(cfg,a,b,(None,0,0,0,'none',c['filt']),base=b0,cap=cap,spmult=sp)
def ok(r): return r[0]>0 and r[1]<=300 and not r[4]
def val(c):
    per=[('2012-01-01','2024-01-01'),('2024-01-01','2026-12-01')]; base=wropt.SIG[(c['n'],c['thr'])]; out=dict(c)
    allok=True
    for nm,(a,b) in zip(['pre','post'],per):
        r=R(c,a,b); out[nm]=f"{r[0]:.0f} dd{r[1]:.0f} n{r[2]} w{r[3]/max(r[2],1):.0%}"
        co=np.array([R(c,a,b,base=np.where(base!=0,np.random.default_rng(s).choice([-1.,1.],len(base)),0.),cap=1e6)[0] for s in range(8)])
        ok_i=np.where(lib.M['atr_d']>0)[0]; ra=[]
        for s in range(8):
            z=np.zeros_like(base); z[ok_i]=base[ok_i][np.random.default_rng(1000+s).permutation(len(ok_i))]; ra.append(R(c,a,b,base=z,cap=1e6)[0])
        ra=np.array(ra); beat=r[0]>co.mean()+2*co.std() and r[0]>ra.mean()+2*ra.std()
        sp=R(c,a,b,sp=1.5)[0]; sp2=R(c,a,b,sp=2.0)[0]
        out[nm+'_base']=f"coin {co.mean():.0f}±{co.std():.0f} rand {ra.mean():.0f}±{ra.std():.0f} beat {beat}"; out[nm+'_sp']=f"{sp:.0f}/{sp2:.0f}"
        allok&=ok(r) and beat and sp>0 and r[3]>=0.6*max(r[2],1)
    rng=np.random.default_rng(3); wk=[]
    for w in pd.date_range('2012-01-02','2026-11-02',freq='W-MON'):
        st=w+pd.Timedelta(hours=int(rng.integers(0,72))); r=R(c,str(st)[:16],str(st+pd.Timedelta(days=7))[:16]); wk.append((r[0],r[1]))
    wk=np.array(wk); out['wk']=f"win {(wk[:,0]>0).mean():.0%} worst {wk[:,0].min():.0f} dd>300 {(wk[:,1]>300).mean():.1%}"; allok&=(wk[:,1]>300).mean()==0
    yr=[]
    for s in rng.choice(pd.date_range('2012-01-02','2025-11-01',freq='D'),40,replace=False):
        s=pd.Timestamp(s); r=R(c,str(s)[:10],str(s+pd.Timedelta(days=365))[:10]); yr.append((r[0],r[1]))
    yr=np.array(yr); out['yr1']=f"pos {(yr[:,0]>0).mean():.0%} worst {yr[:,0].min():.0f} maxdd {yr[:,1].max():.0f}"
    nb=[];
    for k in keys:
        v=G[k]; i=v.index(c[k])
        for di in (-1,1):
            if 0<=i+di<len(v) and k not in ('dirm','win','exit','filt','addm','n','thr'): d=dict(c); d[k]=v[i+di]; nb.append(ok(R(d,*per[0])))
    out['neigh']=f"{sum(nb)}/{len(nb)}"; allok&=sum(nb)>=len(nb)/2
    out['years']=' '.join(f"{y%100}:{R(c,f'{y}-01-01',f'{y+1}-01-01')[0]:.0f}" for y in range(2012,2027))
    out['PASS']=bool(allok); return out
if __name__=='__main__':
    D=pd.read_csv(f'res/quick_{P}{__import__('os').environ.get('TAG','')}.csv')
    m=(D.pre_pnl>0)&(D.pre_dd<=300)&(D.pre_n>=30)&(D.pre_w>=0.6*D.pre_n)
    D=D[m].assign(sc=lambda x:x.pre_pnl/x.pre_dd.clip(lower=100)).sort_values('sc',ascending=False).head(K)
    C=[{k:(r[k].item() if hasattr(r[k],'item') else r[k]) for k in keys} for _,r in D.iterrows()]
    with Pool(3,initializer=wropt.init) as pool: O=pool.map(val,C,chunksize=1)
    O=pd.DataFrame(O); O.to_csv(f'res/quickval_{P}{__import__('os').environ.get('TAG','')}.csv',index=False)
    print(P,'quickval',len(O),'PASS',int(O.PASS.sum()),flush=True)
    for _,r in O.iterrows(): print(r.to_dict(),flush=True)

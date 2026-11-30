# Port every passing paper rule (A,B,U,I,T,W,D,Q,L) unchanged (ATR units, min lots) to every audited market and run the full check.
import numpy as np, pandas as pd, sys, lib, lib2, brainlab as B
from multiprocessing import Pool
RULES={ # sig, cfg(dirm,win,step,stepm,ne,am,tp,stop,exit,addm), filt
 'A %R2-80 calm':(('wr',2,80),('both','once',.15,1.0,2,1.5,.5,3.0,'sigoff',0),'calm'),
 'B %R2-80 calm 5-day':(('wr',2,80),('both','once',.6,1.5,1,2.0,.5,3.0,'5day',0),'calm'),
 'U %R5-90 calm':(('wr',5,90),('long','day',.6,1.0,1,2.0,.3,1.5,'none',1),'calm'),
 'I IBS long':('ibs',('long','once',.25,1.5,2,1.0,.5,0.0,'sigoff',0),'none'),
 'T IBS<0.1 all-day':('ibs10',('long','day',.4,1.0,1,2.0,.5,3.0,'5day',0),'none'),
 'W Turnaround Tue':('turn_tue',('long','day',.6,1.0,1,2.0,.5,3.0,'5day',1),'none'),
 'D 2-signal dip':('dip2',('long','once',.4,1.5,1,2.0,.5,3.0,'sigoff',1),'calm'),
 'Q 3-signal quick dip':('dip3',('long','day',.15,1.5,0,1.0,.15,0.0,'sigoff',1),'calm'),
 'L 5-day low':('low5',('both','once',.25,1.0,1,1.5,.3,0.0,'5day',1),'none'),
}
S={}
def init(P):
    lib2.init(P); M=lib.M
    S['wr',2,80]=B.wr_sig(2,80,M); S['wr',5,90]=B.wr_sig(5,90,M)
    for k in ['ibs','ibs10','turn_tue','low5','down3','rsi2','connorsR3']: S[k]=lib.daily(k)
    cnt=np.clip(S['wr',2,80],0,1)+sum(np.clip(S[k],0,1) for k in ['ibs','ibs10','low5','down3','turn_tue','rsi2','connorsR3'])
    S['dip2']=(cnt>=2).astype(float); S['dip3']=(cnt>=3).astype(float)
    t=pd.to_datetime(M['t'],unit='m'); S['y0']=max(2012,t[300*1440 if len(t)>300*1440 else 0].year+1)
def R(sig,c,filt,a,b,base=None,cap=3000.0,sp=1.0):
    cfg=('wr2',)+tuple(c); return lib2.one(cfg,a,b,(None,0,0,0,'none',filt),base=S[sig] if base is None else base,cap=cap,spmult=sp)
def ok(r): return r[0]>0 and r[1]<=300 and not r[4]
def val(name):
    sig,c,filt=RULES[name]; y0=S['y0']; per=[(f'{y0}-01-01','2024-01-01'),('2024-01-01','2026-12-01')]; base=S[sig]; out=dict(market=lib.P,bot=name); allok=True
    for nm,(a,b) in zip(['pre','post'],per):
        r=R(sig,c,filt,a,b); out[nm]=f"{r[0]:.0f} dd{r[1]:.0f} n{r[2]} w{r[3]/max(r[2],1):.0%}"
        if r[2]<10: allok=False; continue
        co=np.array([R(sig,c,filt,a,b,base=np.where(base!=0,np.random.default_rng(s).choice([-1.,1.],len(base)),0.),cap=1e6)[0] for s in range(8)])
        ok_i=np.where(lib.M['atr_d']>0)[0]; ra=[]
        for s in range(8):
            z=np.zeros_like(base); z[ok_i]=base[ok_i][np.random.default_rng(1000+s).permutation(len(ok_i))]; ra.append(R(sig,c,filt,a,b,base=z,cap=1e6)[0])
        ra=np.array(ra); beat=r[0]>co.mean()+2*co.std() and r[0]>ra.mean()+2*ra.std(); sp=R(sig,c,filt,a,b,sp=1.5)[0]
        out[nm+'_base']=f"beat {beat}"; allok&=ok(r) and beat and sp>0 and r[3]>=0.6*max(r[2],1)
    rng=np.random.default_rng(3); wk=[]
    for w in pd.date_range(f'{y0}-01-02','2026-11-02',freq='W-MON'):
        st=w+pd.Timedelta(hours=int(rng.integers(0,72))); r=R(sig,c,filt,str(st)[:16],str(st+pd.Timedelta(days=7))[:16]); wk.append(r[1])
    out['wk_dd>300']=f"{(np.array(wk)>300).mean():.1%}"; allok&=(np.array(wk)>300).mean()==0
    nb=[]
    for i,f in ((2,.75),(2,1.25),(6,.75),(6,1.25),(7,.75),(7,1.25)):
        d=list(c); 
        if d[i]==0: continue
        d[i]=round(d[i]*f,3); nb.append(ok(R(sig,d,filt,*per[0])))
    out['neigh']=f"{sum(nb)}/{len(nb)}"; allok&=sum(nb)>=len(nb)/2
    out['years']=' '.join(f"{y%100}:{R(sig,c,filt,f'{y}-01-01',f'{y+1}-01-01')[0]:.0f}" for y in range(y0,2027))
    out['PASS']=bool(allok); return out
if __name__=='__main__':
    P=sys.argv[1]
    with Pool(3,initializer=init,initargs=(P,)) as pool: O=pool.map(val,list(RULES),chunksize=1)
    O=pd.DataFrame(O); O.to_csv(f'res/portall_{P}.csv',index=False)
    print(P,'portall PASS',int(O.PASS.sum()),flush=True)
    for _,r in O.iterrows(): print(f"{P} | {r.bot} | pre {r.pre} | post {r.post} | {r.years} | PASS {r.PASS}",flush=True)

# VIX filters on every paper bot: filtered result vs randomly skipping the same share of signal days (8 seeds), both periods.
import numpy as np, pandas as pd, sys, lib, lib2, portall as PA
from multiprocessing import Pool
EXTRA={'XAUUSD':{'G ibs eod':('ibs',('long','once',.6,1.0,1,2.0,.2,1.5,'eod',1),'none'),'G1':('ibs',('long','once',.4,1.5,1,1.5,.3,0.0,'eod',0),'none'),'G3':('ibs',('long','once',.4,1.0,3,1.0,.1,3.0,'eod',1),'none')},
 'EURUSD':{'F1 rsi2':('rsi2',('both','once',.15,1.5,2,1.5,.3,0.0,'2day',1),'none'),'F2 wr10':('wr10',('long','day',.10,1.5,3,2.0,.3,0.0,'nextopen',0),'none')},
 'GBPUSD':{'F3 low5':('low5',('both','once',.15,1.0,2,2.0,.2,3.0,'nextopen',1),'none'),'F4 rsi3':('rsi3',('both','day',.40,1.0,2,2.0,.3,1.0,'2day',1),'calm')}}
HOME={'SPXUSD':['A %R2-80 calm','B %R2-80 calm 5-day','I IBS long','T IBS<0.1 all-day','W Turnaround Tue','D 2-signal dip','Q 3-signal quick dip','L 5-day low'],'NSXUSD':['U %R5-90 calm']}
FL=['lvl20','lvl25','hi20','nospike','spike','contango','backw','vrsi_lo','vrsi_hi','pct_lo','pct_hi']
PER=[('2012-01-01','2024-01-01'),('2024-01-01','2026-12-01')]
def init(P):
    PA.init(P)
    for k in ['rsi2','rsi3','wr10']: PA.S[k]=lib.daily(k)
def job(a):
    name,fl=a; sig,c,filt=RULES[name]; base=PA.S[sig]; out=dict(market=lib.P,bot=name,filt=fl); ok=True
    for nm,(x,y) in zip(['pre','post'],PER):
        r0=PA.R(sig,c,filt,x,y)
        if fl=='none': out[nm]=f"{r0[0]:.0f} dd{r0[1]:.0f} n{r0[2]}"; continue
        m=lib.M['F_'+fl]; r=PA.R(sig,c,filt,x,y,base=base*m)
        frac=((base!=0)&(m>0)).sum()/max((base!=0).sum(),1); ra=[]
        for s in range(8):
            keep=np.random.default_rng(s).random(len(base))<frac; ra.append(PA.R(sig,c,filt,x,y,base=base*keep)[0])
        ra=np.array(ra); beat=r[0]>ra.mean()+2*ra.std(); better=r[0]/max(r[1],50)>r0[0]/max(r0[1],50)
        out[nm]=f"{r[0]:.0f} dd{r[1]:.0f} n{r[2]} (all {r0[0]:.0f}/dd{r0[1]:.0f}; rand-skip {ra.mean():.0f}±{ra.std():.0f})"
        ok&=bool(r[0]>0 and r[1]<=300 and beat and better)
    out['PASS']=ok if fl!='none' else None; return out
if __name__=='__main__':
    P=sys.argv[1]; RULES=dict(PA.RULES); RULES.update(EXTRA.get(P,{})); names=HOME.get(P,list(EXTRA.get(P,{})))
    with Pool(4,initializer=init,initargs=(P,)) as pool: O=pool.map(job,[(n,f) for n in names for f in ['none']+FL],chunksize=1)
    O=pd.DataFrame(O); O.to_csv(f'res/vixfilt_{P}.csv',index=False); print(P,'vixfilt PASS',int((O.PASS==True).sum()),flush=True)
    for _,r in O[O.PASS==True].iterrows(): print(f"{P} | {r.bot} | {r.filt} | pre {r.pre} | post {r.post}",flush=True)

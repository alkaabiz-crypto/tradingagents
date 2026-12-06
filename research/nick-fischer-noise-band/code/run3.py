import sys; sys.path.insert(0,'/home/user/nbcode'); from nb import *
import pickle
rng=np.random.default_rng(7)
def tot(T,a,b): x=T[(T.day>=a)&(T.day<=b)]; return x.usd.sum()
for mk in MK:
    D=pickle.load(open(f'/home/user/st/D_{mk}.pkl','rb')); s=signals(D)
    for (tp,sl) in ((None,None),(None,0.25),(None,0.5),(0.5,0.5)):
        T=run(mk,D,s,tp=tp,sl=sl); real_in=tot(T,'2012','2023-12-31'); real_out=tot(T,'2024','2027')
        # random 1: same days & same entry times, random direction
        r1=[];r2=[]
        for k in range(200):
            s1=[(i,t,rng.choice([-1,1])) for i,t,dr in s]; R=run(mk,D,s1,tp=tp,sl=sl); r1.append((tot(R,'2012','2023-12-31'),tot(R,'2024','2027')))
            # random 2: same day count, random days, random time in window, direction = side of open at that time (naive momentum)
            ii=rng.choice(np.where(np.isfinite(D['atr'])&np.isfinite(D['sig'][:,0]))[0],len(s),replace=False)
            s2=[]
            for i in ii:
                t=rng.choice(SIG); s2.append((i,t,1 if D['c'][i,t]>D['op'][i] else -1))
            R=run(mk,D,s2,tp=tp,sl=sl); r2.append((tot(R,'2012','2023-12-31'),tot(R,'2024','2027')))
        r1=np.array(r1); r2=np.array(r2)
        print(f'{mk} tp={tp} sl={sl}: real in {real_in:.0f} out {real_out:.0f} | rand-dir pctile in {(r1[:,0]<real_in).mean()*100:.0f}% out {(r1[:,1]<real_out).mean()*100:.0f}% | naive-momentum random-day pctile in {(r2[:,0]<real_in).mean()*100:.0f}% out {(r2[:,1]<real_out).mean()*100:.0f}% (naive median in {np.median(r2[:,0]):.0f} out {np.median(r2[:,1]):.0f})',flush=True)
    # neighbours for USTEC sl=0.5 hold-to-close
    for band in (1.0,1.25,1.5):
        for orb in (0,0.3,0.5):
            for vw in (True,False):
                ss=signals(D,band=band,orb=orb,use_vw=vw); st=stats(run(mk,D,ss,sl=0.5))
                print(f'  {mk} band {band} orb {orb} vwap {vw}: in {st["2012-23"]["usd_yr"]}/yr dd {st["2012-23"]["dd"]} t {st["2012-23"]["t"]} | 24+ {st["2024+"]["usd_yr"]}/yr dd {st["2024+"]["dd"]}',flush=True)

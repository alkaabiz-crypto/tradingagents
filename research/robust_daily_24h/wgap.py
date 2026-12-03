# Run 2: gap-down open reversal on 8 indices. At local open + delay, if price <= prior close - k*ATR (yesterday's ATR) and index above 200d,
# buy; TP +tp*ATR, stop -sl*ATR, else exit at the local cash decision time. Random check: same number of random up-trend days, same entry time.
import numpy as np, pandas as pd, itertools, wmin_grid as G, intra
def run(p,delay,k,tp,sl,placebo=None):
    z,mm,day,up,atr,pc,D,o0,dec=intra.prep(p); fx,cost=G.MK[p]; T=o0+delay; C=z['c'];H=z['h'];L=z['l']
    idx=np.where(mm==T)[0]; dser=pd.DatetimeIndex(day); cand=[]
    for i in idx:
        d=dser[i]
        if d not in up.index or not up.loc[d] or not (atr.loc[d]>0) or pd.isna(pc.loc[d]): continue
        cand.append((i,d,(C[i]-pc.loc[d])/atr.loc[d]))
    if placebo is None: sel=[x for x in cand if x[2]<=-k]
    else:
        n=sum(1 for x in cand if x[2]<=-k); rng=np.random.default_rng(placebo); sel=[cand[j] for j in rng.choice(len(cand),n,replace=False)] if n else []
    tr=[]
    for i,d,g in sel:
        a=atr.loc[d]; ent=C[i]+cost; end=min(i+(dec-T),len(C)-1); hh=H[i+1:end+1]; ll=L[i+1:end+1]
        tpp=ent+tp*a; stp=ent-sl*a; ht=np.where(hh>=tpp)[0]; hs=np.where(ll<=stp)[0]
        ft=ht[0] if len(ht) else 10**9; fs=hs[0] if len(hs) else 10**9
        ex=stp if (fs<=ft and fs<10**9) else (tpp if ft<10**9 else C[end])
        lot=1000/(C[-1]*fx); tr.append((d,lot*fx*(C[-1]/C[i])*(ex-ent)))
    return pd.DataFrame(tr,columns=['date','pnl'])
for g in itertools.product([5,15],[0.5,1.0],[0.2,0.3],[2.0,3.0]):
    A=pd.concat([run(p,*g) for p in G.MK]).sort_values('date'); s=intra.st(A)
    pl=[intra.st(pd.concat([run(p,*g,placebo=k) for p in G.MK]).sort_values('date')) for k in range(5)]
    print(g,' | '.join(f'n{x[0]} w{x[1]} {x[2]:+.0f}/yr dd{x[3]:.0f}' for x in s),'| rnd',[round(np.median([q[j][2] for q in pl])) for j in range(3)],flush=True)

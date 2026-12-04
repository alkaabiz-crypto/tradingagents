# Round 32: mark-to-market candidate (paper logic + gap fills, daily Yahoo 1990-2026): marked drawdowns and -$300 kill chance with open losses included.
import numpy as np, pandas as pd
src=open('r3ah.py').read()
old="""            if l<=ent-3*a: px=ent-3*a
            elif h>=ent+tpm*a: px=ent+tpm*a"""
new="""            o_=X.open.iloc[i]
            if i>0 and o_!=X.close.iloc[i-1] and o_<=ent-3*a: px=o_
            elif i>0 and o_!=X.close.iloc[i-1] and o_>=ent+tpm*a: px=o_
            elif l<=ent-3*a: px=ent-3*a
            elif h>=ent+tpm*a: px=ent+tpm*a"""
src=src.replace(old,new)
# add daily marking: after each day, record realized + open marks
src=src.replace("            taken+=1\n","            taken+=1\n    mk=0.0\n    for (n_,_p),(ent,a,q,tpm) in pos.items():\n        X_=data[n_][0]\n        if d in X_.index: last[n_]=X_.close.loc[d]\n        mk+=q*(last.get(n_,ent)-ent)\n    marks.append((d,mk))\n")
src=src.replace("pos={}; tr=[]","pos={}; tr=[]; marks=[]; last={}")
src=src.split("T=pd.DataFrame(tr")[0]
exec(src)
R=pd.DataFrame(tr,columns=['date','pnl']).groupby('date').pnl.sum()
Mk=pd.Series(dict(marks)); idx=Mk.index
eq=R.reindex(idx).fillna(0).cumsum()+Mk   # marked equity
closed=R.reindex(idx).fillna(0).cumsum()
for a,b in (('1990','2012'),('2012','2020'),('2020','2024'),('2024','2027')):
    m=(idx>=a)&(idx<b); e=eq[m]-eq[m].iloc[0]; c=closed[m]-closed[m].iloc[0]
    print(f'{a}-{b}: marked worst drop {(e-e.cummax()).min():.0f} | closed-trade worst drop {(c-c.cummax()).min():.0f}')
dchg=eq.diff().fillna(0); dchg=dchg[dchg.index>='1991-01-01']
per=dchg.index.to_period('M'); pool=[g.values for _,g in dchg.groupby(per)]
def sim(pool,N=10000,H=12,seed=1):
    rng=np.random.default_rng(seed); k6=k12=0; end=[]
    for _ in range(N):
        e=0.0; hit6=hit12=False
        for m in range(H):
            mo=pool[rng.integers(len(pool))]; path=e+np.cumsum(mo); 
            if len(path) and path.min()<=-300: hit12=True; hit6|=m<6
            e=path[-1] if len(path) else e
        k6+=hit6; k12+=hit12; end.append(e)
    end=np.array(end); return k6/N,k12/N,(end>0).mean(),np.median(end),np.percentile(end,5)
for lab,a,b in (('all 1991-2026','1991','2027'),('2012-2026','2012','2027'),('1991-2011','1991','2012')):
    pl=[g.values for p,g in dchg.groupby(per) if pd.Period(a+'-01')<=p<pd.Period(b+'-01')]
    r=sim(pl); print(f'{lab:14s} marked: kill within 6 mo {100*r[0]:.1f}% | 12 mo {100*r[1]:.1f}% | up after 12 mo {100*r[2]:.0f}% | median {r[3]:+.0f} | 5th pct {r[4]:+.0f}')

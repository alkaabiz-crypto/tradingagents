# Round 31: risk of hitting the -$300 paper kill. Monthly block bootstrap of the real min-lot candidate (closed-trade P&L by close date), 1991-2026, 10,000 paths.
import numpy as np, pandas as pd
src=open('r3o.py').read().split("US=['SPXUSD'")[0]; exec(src)
US=['SPXUSD','NSXUSD']
T=pd.concat([build(dailies,US+['JPXJPY'],['GRXEUR']), build(mins,US+['JPXJPY'],['GRXEUR'])]).sort_values('date')
s=T.set_index('date').pnl; s=s[s.index>='1991-01-01']
mon=[g.values for _,g in s.groupby(s.index.to_period('M'))]
allm=pd.period_range('1991-01','2026-11',freq='M'); byp={p:g.values for p,g in s.groupby(s.index.to_period('M'))}
months=[byp.get(p,np.array([])) for p in allm]
def sim(pool,N=10000,H=12,seed=1):
    rng=np.random.default_rng(seed); k6=k12=0; end=[]
    for _ in range(N):
        eq=0.0; mn=0.0; hit6=hit12=False
        for m in range(H):
            for x in pool[rng.integers(len(pool))]:
                eq+=x; mn=min(mn,eq)
            if mn<=-300:
                hit12=True; hit6|= m<6
        k6+=hit6; k12+=hit12; end.append(eq)
    end=np.array(end); return k6/N,k12/N,(end>0).mean(),np.median(end),np.percentile(end,5)
for lab,a,b in (('all 1991-2026','1991-01','2026-11'),('2012-2026 only','2012-01','2026-11'),('1991-2011 only','1991-01','2011-12')):
    pool=[mo for p,mo in zip(allm,months) if pd.Period(a)<=p<=pd.Period(b)]
    r=sim(pool); print(f'{lab:16s} kill hit within 6 mo {100*r[0]:.1f}% | within 12 mo {100*r[1]:.1f}% | up after 12 mo {100*r[2]:.0f}% | median 12-mo {r[3]:+.0f} | 5th pct {r[4]:+.0f}')

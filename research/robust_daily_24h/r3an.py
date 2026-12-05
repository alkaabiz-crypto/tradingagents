# Round 34: Mix A per-leg and leave-one-out on the daily paper logic (gap fills on), plus closed-trade bootstrap of the -$400 kill.
import numpy as np, pandas as pd
exec(open('r3am.py').read().split("for gap in (False,True):")[0])
MA=run(True); MA['leg']=MA.rule+' '+MA.m
ER=(('1990','2012',21.6),('2012','2020',8),('2020','2024',4),('2024','2027',2.9))
def ev(T):
    s=T.groupby('date').pnl.sum().sort_index(); r=[]
    for a,b,y in ER:
        q=s[(s.index>=a)&(s.index<b)]; eq=q.cumsum(); r.append((q.sum()/y,-(eq-eq.cummax()).min()))
    return r
base=ev(MA); print('all 7       ',' | '.join(f'{p:+.0f}/yr dd{d:.0f}' for p,d in base))
for leg in MA.leg.unique():
    print(f'{leg:12s} alone',' | '.join(f'{p:+.0f}/yr dd{d:.0f}' for p,d in ev(MA[MA.leg==leg])))
    r=ev(MA[MA.leg!=leg]); better=all(r[i][0]/max(r[i][1],1)>base[i][0]/max(base[i][1],1) for i in range(4))
    print(f'   without {leg:12s}',' | '.join(f'{p:+.0f}/yr dd{d:.0f}' for p,d in r),'| profit/drop better in all eras' if better else '')
s=MA.groupby('date').pnl.sum(); s=s[s.index>='1991-01-01']; per=s.index.to_period('M')
allm=pd.period_range('1991-01','2026-11',freq='M'); byp={p:g.values for p,g in s.groupby(per)}; pool=[byp.get(p,np.array([])) for p in allm]
rng=np.random.default_rng(1); k6=k12=0; end=[]
for _ in range(10000):
    e=0.0; h6=h12=False
    for m in range(12):
        x=pool[rng.integers(len(pool))]
        if len(x):
            path=e+np.cumsum(x)
            if path.min()<=-400: h12=True; h6|=m<6
            e=path[-1]
    k6+=h6; k12+=h12; end.append(e)
end=np.array(end); print(f'bootstrap: -$400 kill within 6 mo {k6/100:.1f}% | 12 mo {k12/100:.1f}% | up after 12 mo {100*(end>0).mean():.0f}% | median {np.median(end):+.0f} | 5th pct {np.percentile(end,5):+.0f}')

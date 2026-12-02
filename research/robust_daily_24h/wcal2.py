# Checks on c_mon2: overlap with 3-down, version without 3-down days, weekday neighbours (2-down ending on each weekday), per market, ETFs.
import numpy as np, pandas as pd, wcal, sigs, wmin_union as U, wmin_grid as G, wsearch as W, intra
from wmin_full import st3
_r=sigs.raw
def xraw(spec,D):
    k=spec[0]; c=D.Close; dn=c<c.shift(); d2=dn&dn.shift(1,fill_value=False); d3=d2&dn.shift(2,fill_value=False)
    if k=='x_d2wd': return d2&(D.index.weekday==spec[1])
    if k=='x_mon2no3': return d2&(D.index.weekday==0)&~d3
    return _r(spec,D)
sigs.raw=xraw
z,D=G.load('SPXUSD'); a=sigs.make(('c_mon2',),D,None); b=sigs.make(('downN',3),D,None); print('US500: mon2 days',int(a.sum()),'also 3-down',int((a*b).sum()))
def show(name,sp,tp=0.3):
    A=pd.concat([U.run([sp],p,tp,3.0) for p in G.MK]).sort_values('date'); s=st3(A); a=W.stats(wcal.drun(sp,tp),'1990-01-01','2012-01-01')
    pl=[st3(pd.concat([U.run([sp],p,tp,3.0,placebo=900+k) for p in G.MK]).sort_values('date')) for k in range(5)]
    print(f'{name:16s} TP{tp}: 1990-2011 n{a[0]} w{a[1]} {a[2]:+.0f}/yr dd{a[3]:.0f} |',' | '.join(f'n{x[0]} w{x[1]} {x[2]:+.0f}/yr dd{x[3]:.0f}' for x in s),'| rnd',[round(np.median([q[j][2] for q in pl])) for j in range(3)],flush=True)
    return A
show('mon2 not 3-down',('x_mon2no3',))
for wd in range(5): show(f'2-down ends wd{wd}',('x_d2wd',wd))
A=pd.concat([U.run([('c_mon2',)],p,0.3,3.0).assign(m=p) for p in G.MK])
for p,q in A.groupby('m'): print(p,' | '.join(f'{x[2]:+.0f}/yr dd{x[3]:.0f}' for x in st3(q.sort_values('date'))))

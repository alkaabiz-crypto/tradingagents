import pandas as pd, numpy as np, guard as G, sys
from crash import run
from guard_test import mk_for, lotfn_for
d=G.d
CANDS=[(('curve2_24m','hike1'),False,20),(('credit_z1','hike1'),True,20),(('curve3_now','credit_z1'),True,20),(('credit_z1','hike05'),False,20),((),False,20),((),False,0)]
if len(sys.argv)>1: CANDS=CANDS[:int(sys.argv[1])]
for c,ex,N in CANDS:
    print('=== warn',c,'exit' if ex else 'block','eqf',N)
    for p in ('natural','low_first','high_first'):
        P=run(c,ex,p,start='1990-01-02',end='2026-11-14',N=N); y=P.groupby(P.date.dt.year).pnl.sum()
        a=G.st(P,'1990-01-01','2012-01-01'); b=G.st(P,'2012-01-01','2024-01-01'); cc=G.st(P,'2024-01-01','2026-12-01')
        print(f" {p}: 90-11 {a['per_yr']}/yr drop {a['drop']} lose {a['losing']} | 12-23 {b['per_yr']}/{b['drop']} | 24-26 {cc['per_yr']}/{cc['drop']} | 2000-02 {y.reindex([2000,2001,2002]).fillna(0).sum():.0f} 2008 {y.get(2008,0):.0f} 2022 {y.get(2022,0):.0f}")
        if p=='natural': print('   yrs',{k:int(v) for k,v in y.round().items()})
        for tn,(T,st,cs) in {'US30':(d['^DJI'],'1993-01-01',1.0),'Russell':(d['^RUT'],'1990-01-01',1.0),'DAX':(d['^GDAXI'],'1994-01-01',1.16)}.items():
            Q=run(c,ex,p,mk=mk_for(T),start=st,end='2026-11-14',lotfn=lotfn_for(T,cs),cs=cs,N=N); s=G.st(Q,'1990-01-01','2026-12-01')
            print(f"    {tn}: {s['per_yr']}/yr drop {s['drop']} lose {s['losing']}")

import pandas as pd, guard as G
from stop_test import run, home
from guard_test import mk_for, lotfn_for
d=G.d; mods={'stop':3.0,'ne':0}
for p in ('natural','low_first','high_first'):
    P=run('IWD',mods,home,p)
    a=G.st(P,'1990-01-01','2012-01-01'); c=G.st(P,'2024-01-01','2026-12-01'); y=P.groupby(P.date.dt.year).pnl.sum()
    print(p,'90-11',a,'| 24-26',c,'| 2022',round(y.get(2022,0)))
    if p=='natural': print('  years',y.round().astype(int).to_dict())
    for tn,(T,st,cs) in {'US30':(d['^DJI'],'1993-01-01',1.0),'Russell':(d['^RUT'],'1990-01-01',1.0),'DAX':(d['^GDAXI'],'1994-01-01',1.16)}.items():
        Q=run('IWD',mods,mk_for(T),p,start=st,lotfn=lotfn_for(T,cs),cs=cs); print('   ',tn,G.st(Q,'1990-01-01','2026-12-01'))

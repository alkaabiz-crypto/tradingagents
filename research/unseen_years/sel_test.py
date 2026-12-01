import pandas as pd, guard as G
res=pd.read_pickle('guard_res.pkl'); paths=('natural','low_first','high_first')
# selection rule decided on 2012-23 home data only: positive in all 3 paths and drop <= $300 (rounded tolerance 5%)
keep={}
for g in ('none','frozen'):
    ks=[]
    for bot in 'UITWDV':
        ok=True
        for p in paths:
            P=res[(g,p,'home')]; s=G.st(P[P.bot==bot],'2012-01-01','2024-01-01')
            if s['per_yr']<=0 or s['drop']< -315: ok=False
        if ok: ks.append(bot)
    keep[g]=ks; print(g,'selected on 2012-23:',ks)
for g in ('none','frozen'):
    ks=keep[g]; print('=== guard',g,'bots',ks)
    for p in paths:
        P=res[(g,p,'home')]; P=P[P.bot.isin(ks)]
        a=G.st(P,'1990-01-01','2012-01-01'); b=G.st(P,'2012-01-01','2024-01-01'); c=G.st(P,'2024-01-01','2026-12-01')
        y=P.groupby(P.date.dt.year).pnl.sum()
        print(f' {p}: 90-11 {a}\n   12-23 {b}\n   24-26 {c}\n   2008 {y.get(2008,0):.0f} 2022 {y.get(2022,0):.0f}')
        for tn in ('US30','Russell','DAX'):
            Q=res[(g,p,tn)]; Q=Q[Q.bot.isin(ks)]; print(f'    {tn}: {G.st(Q,"1990-01-01","2026-12-01")}')
        if p=='natural': print('   years:',y.round().astype(int).to_dict())

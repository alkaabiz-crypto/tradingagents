import pandas as pd, numpy as np, wmin_grid as G, wsearch as W, sys
ids=[int(x) for x in sys.argv[1:]] or [4822]
for i in ids:
    print('==',i,W.GRID[i]); allR=[]
    for p in G.MK:
        R=G.run(W.GRID[i],p); R['m']=p; allR.append(R); s=G.st(R)
        print(f'  {p}: 2012-23 n{s[0]} w{s[1]} {s[2]:+.0f}/yr dd{s[3]:.0f} | 2024+ n{s[4]} w{s[5]} {s[6]:+.0f}/yr dd{s[7]:.0f}')
    A=pd.concat(allR).sort_values('date'); s=G.st(A); y=A.groupby(A.date.dt.year).pnl.sum().round().astype(int)
    print('  ALL 8:',s,'losing years',(y<0).sum(),y.to_dict())
    U=A[A.m.isin(['SPXUSD','NSXUSD'])]; print('  US only:',G.st(U),U.groupby(U.date.dt.year).pnl.sum().round().astype(int).to_dict())
    pl=[]
    for sd in range(10):
        B=pd.concat([G.run(W.GRID[i],p,placebo=100+sd) for p in G.MK]); pl.append(G.st(B)[2]+0*0)
    print('  random-day 8-market $/yr 2012-23 (10 seeds):',sorted(pl))

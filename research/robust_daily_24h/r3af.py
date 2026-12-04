# Round 27: candidate P&L by signal weekday, 4 eras.
import numpy as np, pandas as pd
src=open('r3o.py').read().split("US=['SPXUSD'")[0]; exec(src)
SI=['SPXUSD','NSXUSD','JPXJPY']; OFF=['GRXEUR']
M=build(mins,SI,OFF).reset_index(drop=True); Dd=build(dailies,SI,OFF).reset_index(drop=True)
for T in (M,Dd): T['wd']=pd.DatetimeIndex(T.day).dayofweek; T['y']=pd.DatetimeIndex(T.date).year
E=[('1990-11',Dd,Dd.y<2012),('2012-19',M,M.y<2020),('2020-23',M,(M.y>=2020)&(M.y<2024)),('2024+',M,M.y>=2024)]
for wd in range(5):
    print(['Mon','Tue','Wed','Thu','Fri'][wd],' | '.join(f'{e}: n{(msk&(T.wd==wd)).sum()} avg {T[msk&(T.wd==wd)].pnl.mean():+.2f}' for e,T,msk in E))
print('all',' | '.join(f'{e}: avg {T[msk].pnl.mean():+.2f}' for e,T,msk in E))

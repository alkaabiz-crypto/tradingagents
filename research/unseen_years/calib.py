import pandas as pd, numpy as np, dcad
d=pd.read_pickle('daily.pkl'); vix=d['^VIX'].close
MK={'SPX':d['^GSPC'],'NDX':d['^NDX']}
rows=[]
for code,b in dcad.B6.items():
    r,R=dcad.replay(MK[b['mkt']],b,vix,start='2012-01-03',end='2026-11-14')
    e=pd.read_pickle(f'/home/user/hd/eq_new_{code}.pkl'); ey=e.groupby(e.index.year).last().diff(); ey.iloc[0]=e.groupby(e.index.year).last().iloc[0]
    dy=R.groupby(pd.DatetimeIndex(R.date).year).pnl.sum().reindex(ey.index).fillna(0)
    eqd=R.pnl.cumsum(); ddd=(eqd-eqd.cummax()).min(); ddm=(e-e.cummax()).min()
    print(f'{code}: minute total {e.iloc[-1]:.0f} drop {ddm:.0f} | daily total {R.pnl.sum():.0f} drop(closed) {ddd:.0f} trades {len(R)} win {(R.pnl>0).mean():.2f} | yearly corr {np.corrcoef(ey.values,dy.values)[0,1]:.2f}')
    rows.append(pd.DataFrame({'minute':ey.round(0),'daily':dy.round(0)}).T.assign(bot=code))
print(pd.concat(rows).to_string())

# Round 20: turn-of-month tilt for the real min-lot candidate. TOM = signal day is one of the last 4 or first 3 trading days of the month (each market's own calendar).
import numpy as np, pandas as pd
src=open('r3o.py').read().split("US=['SPXUSD'")[0]; exec(src)
SI=['SPXUSD','NSXUSD','JPXJPY']; OFF=['GRXEUR']
M=build(mins,SI,OFF).reset_index(drop=True); Dd=build(dailies,SI,OFF).reset_index(drop=True)
TOM={}
for p,m in MD.items():
    ix=pd.DatetimeIndex(W.d[m].index).normalize(); s=pd.Series(1,index=ix); ym=ix.to_period('M')
    fwd=s.groupby(ym).cumcount(); bwd=s[::-1].groupby(ym[::-1]).cumcount()[::-1]
    TOM[p]=set(ix[(fwd.values<3)|(bwd.values<4)])
def tag(T): return np.array([pd.Timestamp(d).normalize() in TOM[m] for d,m in zip(T.day,T.m)])
tM=tag(M); tD=tag(Dd)
M['y']=pd.DatetimeIndex(M.date).year; Dd['y']=pd.DatetimeIndex(Dd.date).year
for lab,T,t,msk in (('1990-11',Dd,tD,Dd.y<2012),('2012-19',M,tM,M.y<2020),('2020-23',M,tM,(M.y>=2020)&(M.y<2024)),('2024+',M,tM,M.y>=2024)):
    a=T[msk&t].pnl; b=T[msk&~t].pnl; print(f'{lab}: TOM n{len(a)} avg {a.mean():+.2f} win {(a>0).mean():.2f} | other n{len(b)} avg {b.mean():+.2f} win {(b>0).mean():.2f}')
report('base',M,Dd)
report('TOM only',M[tM],Dd[tD])
report('1.5x in TOM',M.assign(pnl=M.pnl*np.where(tM,1.5,1)),Dd.assign(pnl=Dd.pnl*np.where(tD,1.5,1)))
rng=np.random.default_rng(9)
for k in range(3):
    rM=rng.random(len(M))<tM.mean(); rD=rng.random(len(Dd))<tD.mean()
    report(' rand 1.5x',M.assign(pnl=M.pnl*np.where(rM,1.5,1)),Dd.assign(pnl=Dd.pnl*np.where(rD,1.5,1)))

# Round 14b: tradingagents candle brain (analytics/candles.py) as a filter on the min-lot candidate's 3-down signals.
# Pick patterns/contexts on 1990-2011 + 2012-23 only, then check 2024+ frozen, then random-subset check.
import sys; sys.path.insert(0,'/home/user/tradingagents')
import numpy as np, pandas as pd
from tradingagents.analytics.candles import detect_patterns, candle_features
src=open('r3o.py').read().split("US=['SPXUSD'")[0]; exec(src)
SI=['SPXUSD','NSXUSD','JPXJPY']; OFF=['GRXEUR']
M=build(mins,SI,OFF).reset_index(drop=True); Dd=build(dailies,SI,OFF).reset_index(drop=True)
TAG={}
for p,m in MD.items():
    X=W.d[m].rename(columns=str.title); X.index=pd.DatetimeIndex(X.index).normalize()
    P=detect_patterns(X); F=candle_features(X)
    P['ibs_lt_0.2']=F.ibs<0.2; P['ibs_gt_0.5']=F.ibs>0.5; P['range_wide_1.5']=F.range_atr>1.5; P['range_narrow_0.8']=F.range_atr<0.8
    P['gap_down_0.5']=F.gap_atr<-0.5; P['at_20d_low']=F.at_20d_low; P['vol_high']=F.atr_pct_rank>0.7; P['vol_low']=F.atr_pct_rank<0.3
    TAG[p]=P
def tag(T):
    rows=[]
    for d,m in zip(pd.DatetimeIndex(T.day).normalize(),T.m):
        P=TAG[m]; rows.append(P.loc[d].values if d in P.index else np.zeros(P.shape[1],bool))
    return pd.DataFrame(rows,columns=TAG['SPXUSD'].columns,index=T.index).astype(bool)
tM=tag(M); tD=tag(Dd)
M['y']=pd.DatetimeIndex(M.date).year; Dd['y']=pd.DatetimeIndex(Dd.date).year
eras=[('1990-11',Dd,tD,Dd.y<2012),('2012-19',M,tM,M.y<2020),('2020-23',M,tM,(M.y>=2020)&(M.y<2024)),('2024+',M,tM,M.y>=2024)]
print(f"{'tag':18s}"+''.join(f'{e:>26s}' for e,*_ in eras))
res=[]
for c in tD.columns:
    line=f'{c:18s}'; vals=[]
    for e,T,t,msk in eras:
        a=T[msk&t[c]].pnl; b=T[msk&~t[c]].pnl
        vals.append((len(a),a.mean() if len(a) else np.nan,b.mean())); line+=f'  n{len(a):4d} avg{a.mean() if len(a) else 0:+6.2f} rest{b.mean():+6.2f}'
    print(line); res.append((c,vals))
print()
report('base',M,Dd)
for c in ('vol_low','three_black_crows','inside_bar','wide_range'):
    report('skip '+c[:9],M[~tM[c]],Dd[~tD[c]])
rng=np.random.default_rng(7)
for k in range(3):
    fm=tM.vol_low.mean(); report('rand skip',M[rng.random(len(M))>fm],Dd[rng.random(len(Dd))>tD.vol_low.mean()])

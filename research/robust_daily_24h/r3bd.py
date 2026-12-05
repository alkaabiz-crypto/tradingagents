# Round 50: NR4 breakout basket (Plan A rule, frozen) on 9 non-BTC coins at $200 notional each (~$1.8k total), cost 0.1%/trade. Placebo: random direction on the same days. Coin holdout: 2018-23 split by coin halves.
import numpy as np, pandas as pd
exec(open('r3bc.py').read().split("res=[]")[0])
COINS=['ETH','XRP','LTC','BNB','SOL','ADA','DOGE','DOT','LINK']
P={};Q={}
for s in COINS:
    d=b[s].dropna(); n,ho=brk(d,'nr4'); P[s]=n*0.2
    for k in range(5):
        rng=np.random.default_rng(10+k); Q.setdefault(k,{})[s]=pd.Series(np.where(ho,rng.choice([-1,1],len(d))*(d.close-d.open)/d.open-C,0)*200,index=d.index)
def st(lab,X):
    t=pd.DataFrame(X).fillna(0).sum(axis=1); o=[]
    for a,z in (('2018','2024'),('2024','2027')):
        q=t[(t.index>=a)&(t.index<z)]; y=(q.index.max()-q.index.min()).days/365; c=q.cumsum(); o.append(f'{q.sum()/y:+.0f}/yr dd{(c-c.cummax()).min():.0f} lossyrs {(q.groupby(q.index.year).sum()<0).sum()}')
    print(f'{lab:24s}',' | '.join(o),flush=True)
st('NR4 basket 9 coins',P)
for k in Q: st(f' random dir {k}',Q[k])
st('coins A (ETH XRP LTC BNB)',{s:P[s] for s in COINS[:4]}); st('coins B (SOL ADA DOGE DOT LINK)',{s:P[s] for s in COINS[4:]})
t=pd.DataFrame(P).fillna(0).sum(axis=1); print('by year',t.groupby(t.index.year).sum().round(0).to_dict())

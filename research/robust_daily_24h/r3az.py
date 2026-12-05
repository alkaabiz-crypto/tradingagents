# Round 46: Mix A minute legs: 2x lot when ATR% in top third (252-day rank at entry); skip-calm (drop bottom third trades); placebo = same share of trades picked at random.
import numpy as np, pandas as pd
exec(open('r3ay.py').read().split("M=pd.concat(out)")[0].replace("<1/3\n","\n"))
M=pd.concat(out); T=tom
rk=M.calm  # now holds the rank
hot=rk>2/3; cold=rk<1/3; print('hot share',round(hot.mean(),2),'cold',round(cold.mean(),2))
def R_(lab,w): rep(lab,pd.concat([M.assign(pnl=w*M.pnl)[['date','pnl']],T[['date','pnl']]]))
R_('1x',np.ones(len(M))); R_('2x when volatile',np.where(hot,2,1)); R_('skip calm',np.where(cold,0,1)); R_('2x volatile + skip calm',np.where(hot,2,np.where(cold,0,1)))
for s in (1,2,3):
    rng=np.random.default_rng(s); h=rng.random(len(M))<hot.mean(); R_(f' rand 2x seed{s}',np.where(h,2,1))

# Candle+oil brain v2: walk-forward gradient boosting on candle shape/pattern features + oil/macro context (lagged 1 day)
# predicting the 2-day forward close move. Retrained every January on data whose outcome was known by then. Saves b2_{P}.npz.
import numpy as np, pandas as pd, sys, lib, brainlab
from sklearn.ensemble import GradientBoostingClassifier
P=sys.argv[1]; lib.init(P); M=lib.M; F=brainlab.feats(M); dates=F.index; c=pd.Series(M['dC'],index=dates)
H=2; fwd=(c.shift(-H)/c-1).values; X=np.nan_to_num(F.values); y=(fwd>0).astype(int); yr=dates.year.values
s200=c.rolling(200).mean(); up=(c>s200).values; dn=(c<s200).values
p=np.full(len(c),0.5)
for Y in range(2015,2027):
    tr=np.where(dates<pd.Timestamp(f'{Y}-01-01')-pd.Timedelta(days=5))[0]; tr=tr[~np.isnan(fwd[tr])]; te=np.where(yr==Y)[0]
    if len(te)==0: continue
    m=GradientBoostingClassifier(n_estimators=200,max_depth=2,learning_rate=0.03,subsample=0.7,random_state=0).fit(X[tr],y[tr])
    p[te]=m.predict_proba(X[te])[:,1]
out={}
for nm,lo,hi in [('brain2',0.42,0.58),('brain2w',0.45,0.55)]:
    s=np.where(p>hi,1.,np.where(p<lo,-1.,0.)); out['D_'+nm]=s; out['D_'+nm+'t']=np.where((s>0)&up,1.,np.where((s<0)&dn,-1.,0.))
ok=yr>=2015; acc=((p[ok]>0.5)==(fwd[ok]>0)).mean()
print(P,'brain2 acc since 2015',round(acc,3),'base up-rate',round((fwd[ok]>0).mean(),3),{k:int((v!=0).sum()) for k,v in out.items()},flush=True)
np.savez(f'b2_{P}.npz',**out)

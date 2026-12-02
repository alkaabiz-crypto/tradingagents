import pandas as pd, numpy as np, guard as G
from crash import run
R=pd.read_csv('crash_design_2012_2023.csv'); out=[]
for _,r in R.iterrows():
    c=() if r.warn=='none' else tuple(r.warn.split('+'))
    ss=[G.st(run(c,bool(r.exit),p,start='1990-01-02',end='2012-01-01',N=int(r.eqf)),'1990-01-01','2012-01-01') for p in ('natural','high_first')]
    out.append(dict(r,old_per_yr=np.mean([s['per_yr'] for s in ss]),old_worst=min(s['drop'] for s in ss)))
O=pd.DataFrame(out); O.to_csv('crash_all_1990_2011.csv',index=False)
print('configs',len(O),'with 1990-2011 worst drop > -700:',(O.old_worst>-700).sum(),' and positive:',((O.old_worst>-700)&(O.old_per_yr>0)).sum())
print(O.sort_values('old_worst',ascending=False).head(10).to_string())
print('rank corr design ratio vs old drop', O.ratio.corr(O.old_worst,method='spearman'))

import pandas as pd, numpy as np, itertools, guard as G, dcad, sys
from warn import WARN, idx
v3=pd.read_pickle('macro/vix3m.pkl'); vx=G.vix.copy(); vx.index=pd.DatetimeIndex(vx.index).normalize()
ts=(vx/v3).dropna(); ts.index=ts.index+pd.Timedelta(days=1)
WARN['vterm']=(ts.reindex(idx,method='ffill')>1).fillna(False)   # only exists from 2006-07 (False before)
SING=list(WARN)+['dc','dd10','dd15']
def gfor(names,exit_):
    g={'exit':exit_}; w=pd.Series(False,index=idx)
    for n in names:
        if n=='dc': g['dc']=True
        elif n.startswith('dd'): g['dd']=int(n[2:])/100
        else: w=w|WARN[n]
    g['warn']=w; return g
def eqfilter(P,N):
    if not N: return P
    P=P.sort_values('open').reset_index(drop=True); closed=[]; curve=[0.0]; keep=[]
    pend=sorted(zip(P.date,P.pnl,range(len(P))))  # shadow: all baskets, realised at close
    j=0; eq=0.0
    for i,row in P.iterrows():
        while j<len(pend) and pend[j][0]<=row.open: eq+=pend[j][1]; curve.append(eq); j+=1
        ma=np.mean(curve[-N:])
        if eq>=ma: keep.append(i)
    return P.loc[keep].sort_values('date')
def run(names,exit_,path,mk=G.MK,start='2012-01-03',end='2024-01-01',lotfn=None,cs=1.0,N=0):
    return eqfilter(G.plan(gfor(names,exit_),mk=mk,path=path,start=start,end=end,lotfn=lotfn,cs=cs),N)
if __name__=='__main__':
    rows=[]
    combos=[()]+[(a,) for a in SING]+[c for c in itertools.combinations(SING,2) if not (c[0][:2]==c[1][:2])]
    for c in combos:
        for ex in (False,True):
            if not c and ex: continue
            for N in (0,20):
                ss=[G.st(run(c,ex,p,N=N),'2012-01-01','2024-01-01') for p in ('natural','low_first','high_first')]
                rows.append(dict(warn='+'.join(c) or 'none',exit=ex,eqf=N,per_yr=np.mean([s['per_yr'] for s in ss]),worst=min(s['drop'] for s in ss),
                                 losing=max(int(s['losing'].split('/')[0]) for s in ss),n=ss[0]['n']))
        print(len(rows),file=sys.stderr)
    R=pd.DataFrame(rows); R['ratio']=R.per_yr/-R.worst; R.to_csv('crash_design_2012_2023.csv',index=False)
    print(R.sort_values('ratio',ascending=False).head(30).to_string())

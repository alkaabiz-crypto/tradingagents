import numpy as np, pandas as pd, wminute as M
def check(p):
    z=M.load(p); t=pd.to_datetime(z['t'],unit='m'); r=pd.Series(np.abs(np.diff(np.log(z['c']),prepend=np.nan)),index=t)
    mm=r.index.hour*60+r.index.minute; out=[]
    weeks={'winter':[f'{y}-01-15' for y in range(2013,2027)],'summer':[f'{y}-07-15' for y in range(2012,2027)],
           'Mar mismatch':[str(pd.Timestamp(f'{y}-03-08')+pd.offsets.Week(weekday=6)+pd.Timedelta(days=1))[:10] for y in range(2012,2027)],
           'Nov mismatch':[str(pd.Timestamp(f'{y}-10-25')+pd.offsets.Week(weekday=6)+pd.Timedelta(days=1))[:10] for y in range(2012,2026)]}
    for lab,starts in weeks.items():
        good=0
        for s in starts:
            q=r[s:str(pd.Timestamp(s)+pd.Timedelta(days=4))[:10]]; qm=q.index.hour*60+q.index.minute
            a=q[(qm>=810)&(qm<815)].mean(); b=q[(qm>=870)&(qm<875)].mean()
            exp_1330 = lab!='winter'
            good+= (a>b)==exp_1330
        out.append(f'{lab}: open spike in expected minute {good}/{len(starts)} weeks')
    return out
for p in ('SPXUSD','NSXUSD'): print(p, check(p))

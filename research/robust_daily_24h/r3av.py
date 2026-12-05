# Round 42: Mix A (daily paper logic) P&L by calendar: month, quad-witching week, US holiday weeks. Spans 1990-2011 vs 2012-26.
import numpy as np, pandas as pd
exec(open('r3ao.py').read().split("M=minute()")[0])
print(MA.columns.tolist(),flush=True)
A=MA.copy(); d=A['d0'] if 'd0' in A else A.date; d=pd.to_datetime(d)
A['m']=d.dt.month; tf=(d.dt.weekday==4)&(d.dt.day.between(15,21)); 
A['qw']=d.dt.month.isin([3,6,9,12])&d.dt.day.between(13,21)
A['hol']=((d.dt.month==11)&d.dt.day.between(20,30))|((d.dt.month==12)&(d.dt.day>=20))|((d.dt.month==7)&d.dt.day.between(1,7))|((d.dt.month==1)&(d.dt.day<=3))
A['span']=np.where(d<'2012','1990-2011','2012-26')
for k in ('m','qw','hol'):
    t=A.groupby(['span',k]).pnl.agg(['count','sum','mean']).round(1); print(t.unstack(0).to_string(),flush=True)

# Round 13: how often is the min-lot candidate (US500/USTEC/JP225 single TP0.4 at min lot, GER40 off, others $500 split) down over 6 months?
import numpy as np, pandas as pd
src=open('r3o.py').read().split("US=['SPXUSD'")[0]; exec(src)
US=['SPXUSD','NSXUSD']
T=pd.concat([build(dailies,US+['JPXJPY'],['GRXEUR']), build(mins,US+['JPXJPY'],['GRXEUR'])]).sort_values('date')
s=T.set_index('date').pnl.resample('D').sum()
s=s[s.index>='1991-01-01']
r6=s.rolling(182).sum().dropna(); r12=s.rolling(365).sum().dropna()
for name,r in (('6-month',r6),('12-month',r12)):
    for a,b in (('1991','2012'),('2012','2027')):
        q=r[(r.index>=a)&(r.index<b)]
        print(f'{name} windows {a}-{b}: negative {100*(q<0).mean():.0f}% of the time, worse than -$80: {100*(q<-80).mean():.0f}%, worse than -$170: {100*(q<-170).mean():.0f}%, worst {q.min():.0f}, median {q.median():.0f}')
y=s.groupby(s.index.year).sum(); print('losing years:',[ (int(k),round(v)) for k,v in y.items() if v<0])

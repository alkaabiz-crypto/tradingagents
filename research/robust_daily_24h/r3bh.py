# Round 54: monthly 500 AED ($136) plan variants. Cash earns 0 (no interest). Month-start rebalance using last month-end adjusted close; 10-month SMA trend with 1% buffer (ON > SMA*1.01, OFF < SMA*0.99, else keep). $1 fee per trade.
# Spans: SPY 1993-2018 (NON-halal proxy), SPY 2019-26 (proxy), HLAL 2019-07+ (halal), SPUS 2020+ (halal).
import numpy as np, pandas as pd
E=pd.read_pickle('halal_etf.pkl'); C=136.0
def plan(px,w,trend):
    m=px.resample('ME').last().dropna(); sma=m.rolling(10).mean(); on=True; sh=0.0; cash=0.0; vals=[]; inv=0
    for i in range(len(m)):
        p=m.iloc[i]; cash+=C; inv+=C
        if trend and i>=10:
            if p>sma.iloc[i]*1.01: on=True
            elif p<sma.iloc[i]*0.99: on=False
        tgt=(w if on else 0)*(sh*p+cash); dv=tgt-sh*p
        if abs(dv)>1: sh+=dv/p; cash-=dv+1
        vals.append((m.index[i],sh*p+cash,inv))
    V=pd.DataFrame(vals,columns=['d','v','inv']).set_index('d'); g=V.v-V.inv  # gain over contributions
    yr=V.v.groupby(V.index.year).last()-V.inv.groupby(V.index.year).last(); lost=(yr.diff().fillna(yr)<0).sum()
    dd=(V.v/V.v.cummax()-1).min()*100
    return f'end ${V.v.iloc[-1]:,.0f} (put in ${V.inv.iloc[-1]:,.0f}) gain {g.iloc[-1]/V.inv.iloc[-1]*100:+.0f}% | worst drop {dd:.0f}% | yrs gain fell {lost}/{len(yr)}'
for s,a,b,lab in (('SPY','1993','2019','SPY 1993-2018 proxy'),('SPY','2019-07','2027','SPY 2019-26 proxy'),('HLAL','2019-07','2027','HLAL 2019-26'),('SPUS','2020','2027','SPUS 2020-26')):
    px=E[s].adj[(E[s].index>=a)&(E[s].index<b)]
    for name,w,t in (('a 60/40 trend (current)',0.6,True),('c 80/20 trend',0.8,True),('d 60/40 no trend',0.6,False),('e 100% no trend',1.0,False),('f 100% trend',1.0,True)):
        print(f'{lab:20s} {name:24s}',plan(px,w,t))

# Round 40: Mix A kill switch and pause rule, closed-trade P&L. Minute legs 2012-26 (+daily TOM) and daily paper logic 1990-2026.
import numpy as np, pandas as pd
exec(open('r3ao.py').read().split("M=minute()")[0])
def kills(T,lab):
    T=T.sort_values('date').reset_index(drop=True); starts=pd.date_range(T.date.min(),T.date.max()-pd.Timedelta(days=365),freq='MS')
    for X in (300,400,500):
        fired=[];after=[]
        for s in starts:
            q=T[T.date>=s]; c=q.pnl.cumsum(); h=np.where(c<=-X)[0]
            if len(h): d=q.date.iloc[h[0]]; fired.append(s); after.append(T[(T.date>d)&(T.date<=d+pd.Timedelta(days=365))].pnl.sum())
        print(f'{lab} kill -{X}: fired from {len(fired)}/{len(starts)} monthly starts; next-12m P&L if continued: median {np.median(after) if after else 0:+.0f}, worst {min(after) if after else 0:+.0f}; first starts {[str(x.date()) for x in fired[:3]]}',flush=True)
def pause(T,lab,dd=200,days=20):
    T=T.sort_values('date').reset_index(drop=True); keep=[];eq=0;pk=0;until=pd.Timestamp(0)
    for d,p in zip(T.date,T.pnl):
        if d<until: keep.append(False); continue
        keep.append(True); eq+=p; pk=max(pk,eq)
        if pk-eq>dd: until=d+pd.Timedelta(days=days); pk=eq
    rep(lab+' pause20d>200',T[np.array(keep)][['date','pnl']]); rep(lab+' base',T[['date','pnl']])
M=pd.concat([minute(),tom]); M=M[M.date>='2012'][['date','pnl']]
D=MA[['date','pnl']]; print('daily range',D.date.min(),D.date.max())
kills(M,'minute'); kills(D,'daily')
pause(M,'minute'); pause(D[D.date>='2012'],'daily12')
Dold=D[D.date<'2012'].sort_values('date'); c=Dold.pnl.cumsum(); print('daily <2012 per yr',round(Dold.pnl.sum()/max(1,(Dold.date.max()-Dold.date.min()).days/365),0),'dd',round((c-c.cummax()).min(),0))

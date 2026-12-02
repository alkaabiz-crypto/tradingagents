# Intraday dip buy: at local time T (minutes before the cash decision bar), if price is below the day's open (or prior close) by k*ATR14
# and the index is above its 200-day average (yesterday), buy; TP +tp*ATR, stop -sl*ATR, else exit at a fixed horizon (cash close same day / next day's close).
import numpy as np, pandas as pd, wmin_grid as G, itertools, sys
from multiprocessing import Pool
TZ={'SPXUSD':('America/New_York',570,955),'NSXUSD':('America/New_York',570,955),'GRXEUR':('Europe/Berlin',540,1045),'UKXGBP':('Europe/London',480,985),
    'JPXJPY':('Asia/Tokyo',540,895),'FRXEUR':('Europe/Paris',540,1045),'AUXAUD':('Australia/Sydney',600,955),'HKXHKD':('Asia/Hong_Kong',570,955)}
P={}
def prep(p):
    if p in P: return P[p]
    z,D=G.load(p); tz,o0,dec=TZ[p]
    t=pd.to_datetime(z['t'],unit='m'); lt=t.tz_localize('UTC').tz_convert(tz).tz_localize(None); mm=(lt.hour*60+lt.minute).values
    day=lt.normalize().values
    c=D.Close; up=(c>c.rolling(200).mean()).shift(1).fillna(False); atr=G.np.nan_to_num(z['atr_d']); atr=pd.Series(atr,index=D.index).shift(1)  # yesterday's ATR
    pc=c.shift(1)
    P[p]=(z,mm,day,up,atr,pc,D,o0,dec); return P[p]
def run(p,tbefore,k,ref,tp,sl,hz,fx_cost=None):
    z,mm,day,up,atr,pc,D,o0,dec=prep(p); fx,cost=G.MK[p]; T=dec-tbefore
    O=z['o'];H=z['h'];L=z['l'];C=z['c']; dates=D.index.values
    # index of first bar of each day's session and the T bar
    idx_t=np.where(mm==T)[0]; trades=[]
    dser=pd.DatetimeIndex(day)
    for i in idx_t:
        d=dser[i]
        if d not in up.index or not up.loc[d] or not (atr.loc[d]>0): continue
        s=np.searchsorted(z['t'],z['t'][i]-(T-o0)) # approx session open bar
        refp=O[s] if ref=='open' else pc.loc[d]
        a=atr.loc[d]; px=C[i]
        if not (refp-px>k*a): continue
        ent=px+cost*0.75+cost*0.25
        end=i+ (dec-T if hz=='close' else 1440*1+ (dec-T))   # minutes ~ bars (approx; gaps make it shorter in time = conservative)
        end=min(end,len(C)-1)
        hh=H[i+1:end+1]; ll=L[i+1:end+1]
        tpp=ent+tp*a; stp=ent-sl*a
        hit_tp=np.where(hh>=tpp)[0]; hit_sl=np.where(ll<=stp)[0]
        ft=hit_tp[0] if len(hit_tp) else 10**9; fs=hit_sl[0] if len(hit_sl) else 10**9
        if fs<=ft and fs<10**9: ex=stp
        elif ft<10**9: ex=tpp
        else: ex=C[end]
        lot=1000/(C[-1]*fx); scl=C[-1]/px
        trades.append((pd.Timestamp(d),lot*fx*scl*(ex-ent)))
        # skip overlapping entries: one trade per day by construction
    return pd.DataFrame(trades,columns=['date','pnl'])
def st(R):
    o=[]
    for a,b,y in (('2012','2020',8.0),('2020','2024',4.0),('2024','2027',2.9)):
        q=R[(R.date>=a)&(R.date<b)]; eq=q.pnl.cumsum(); o.append((len(q),round(float((q.pnl>0).mean()) if len(q) else 0,3),round(q.pnl.sum()/y,1),round(float((eq-eq.cummax()).min()) if len(q) else 0,1)))
    return o
GRID=list(itertools.product([30,60,120,180],[0.3,0.5,0.8,1.2],['open','close'],[0.15,0.3,0.5],[1.0,2.0,3.0],['close','next']))
def job(g):
    return g,{p:st(run(p,*g)) for p in G.MK}
if __name__=='__main__':
    res={}
    with Pool(4) as pool:
        for k,(g,o) in enumerate(pool.imap_unordered(job,GRID,chunksize=4)):
            res[g]=o
            if k%100==0: print(k,len(GRID),flush=True); pd.to_pickle(res,'intra.pkl')
    pd.to_pickle(res,'intra.pkl'); print('done')

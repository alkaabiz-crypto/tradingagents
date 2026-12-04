# Round 26: overnight hold (buy cash close, sell next cash open) on 8 indices, daily Yahoo official open/close. Variants: all days above 200-day, down days above 200-day.
# Real min-lot notionals (US500 1020, USTEC 1250, JP225 1250, GER40 2050, others 1000). Cost = full round-trip spread per wport2.CP. Random check = random up-trend days, same count.
import numpy as np, pandas as pd, wsearch as W, wport2 as P
MD={'SPXUSD':'^GSPC','NSXUSD':'^NDX','GRXEUR':'^GDAXI','UKXGBP':'^FTSE','JPXJPY':'^N225','FRXEUR':'^FCHI','AUXAUD':'^AXJO','HKXHKD':'^HSI'}
NT={'SPXUSD':1020,'NSXUSD':1250,'JPXJPY':1250,'GRXEUR':2050}
ER=((1990,2012),(2012,2020),(2020,2024),(2024,2027))
rows=[]
for p,m in MD.items():
    X=W.d[m]; c=X.close; o=X.open; bad=(o.shift(-1)==c).mean()
    r=(o.shift(-1)/c-1); up=c>c.rolling(200).mean(); dn=c<c.shift()
    n=NT.get(p,1000); cost=P.CP[m]/100
    df=pd.DataFrame({'r':r*n-cost*n,'up':up,'dn':dn,'m':p}).dropna(); df=df[(df.index>=P.ST.get(m,'1990-01-02'))]
    rows.append(df); print(p,'open==prev close share',round(bad,3))
A=pd.concat(rows); A['y']=pd.DatetimeIndex(A.index).year
def st(T,lab):
    out=[]
    for a,b in ER:
        q=T[(T.y>=a)&(T.y<b)].sort_index(); s=q.groupby(level=0).r.sum(); eq=s.cumsum(); dd=(eq-eq.cummax()).min()
        out.append(f'n{len(q)} w{(q.r>0).mean():.2f} {s.sum()/((b-a) if b<2027 else 2.9):+.0f}/yr dd{dd:.0f}')
    print(f'{lab:22s}',' | '.join(out),flush=True)
st(A[A.up],'all days >200d'); st(A[A.up&A.dn],'down days >200d')
rng=np.random.default_rng(5); U_=A[A.up]
for k in range(3):
    st(U_[rng.random(len(U_))<(A.up&A.dn).sum()/len(U_)],' random same count')
for p in ('NSXUSD','SPXUSD'): st(A[(A.m==p)&A.up&A.dn],p+' down >200d')

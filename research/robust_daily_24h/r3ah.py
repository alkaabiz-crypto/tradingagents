# Round 28b: run the exact candidate_paper.py logic (block index until both halves close, max 2/day in close order, US500/USTEC/JP225 single TP0.4, GER40 off)
# over full Yahoo daily history (wsearch W.d) and compare with the backtest numbers (+105/+101/+160/+236 per yr). Same-bar stop-before-target like the paper.
import numpy as np, pandas as pd, wsearch as W, wport2 as P
MD={'AUS200':'^AXJO','JP225':'^N225','HK50':'^HSI','UK100':'^FTSE','FR40':'^FCHI','US500':'^GSPC','USTEC':'^NDX'}
MIN={'US500':1020,'USTEC':1250,'JP225':1250}
data={}
for n,s in MD.items():
    X=W.d[s].copy(); X.index=pd.DatetimeIndex(X.index).normalize(); h,l,c=X.high,X.low,X.close
    atr=pd.concat([h-l,(h-c.shift()).abs(),(l-c.shift()).abs()],axis=1).max(axis=1).rolling(14).mean()
    dn=c<c.shift(); sig=dn&dn.shift(1,fill_value=False)&dn.shift(2,fill_value=False)&(c>c.rolling(200).mean())
    data[n]=(X,atr,sig,P.CP[s]/100)
days=sorted(set().union(*[set(v[0].index) for v in data.values()])); days=[d for d in days if d>=pd.Timestamp('1990-06-01')]
pos={}; tr=[]
for d in days:
    taken=0
    for n in MD:
        X,atr,sig,cp=data[n]
        if d not in X.index: continue
        i=X.index.get_loc(d); h,l,c=X.high.iloc[i],X.low.iloc[i],X.close.iloc[i]
        for k in [k for k in list(pos) if k[0]==n]:
            ent,a,q,tpm=pos[k]; px=None
            if l<=ent-3*a: px=ent-3*a
            elif h>=ent+tpm*a: px=ent+tpm*a
            if px is not None: tr.append((d,q*(px-ent)-q*cp*ent)); del pos[k]
        if sig.iloc[i] and not any(k[0]==n for k in pos) and taken<2 and atr.iloc[i]>0:
            if n in MIN: pos[(n,'s')]=(c,atr.iloc[i],MIN[n]/c,0.4)
            else:
                for part,tpm in (('a',0.3),('b',0.8)): pos[(n,part)]=(c,atr.iloc[i],500/c,tpm)
            taken+=1
T=pd.DataFrame(tr,columns=['date','pnl']).set_index('date').pnl
for a,b,y in (('1990','2012',21.6),('2012','2020',8),('2020','2024',4),('2024','2027',2.9)):
    q=T[(T.index>=a)&(T.index<b)]; eq=q.cumsum(); print(f'{a}-{b}: n{len(q)} win {(q>0).mean():.2f} {q.sum()/y:+.0f}/yr dd{(eq-eq.cummax()).min():.0f}')

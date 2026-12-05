# Round 62: re-pick a $1k mix from passed shadow rules, choosing ONLY on 2012-2023 (profit per drop), crash check 2000-2011 drop < $400, then 2024+ frozen. Same daily paper logic as r3am (robust_dip_paper.bot, gap fills on, official closes).
import os, sys, numpy as np, pandas as pd, wsearch as W, importlib
sys.path.insert(0,'/tmp/claude-0/par'); os.environ['RD_DECPX']='0'; os.environ['RD_START']='2000-01-01'; os.environ['RD_GAPFILL']='1'
import robust_dip_paper as R
def yh(sym):
    if sym=='^VIX': return pd.DataFrame({'close':W.vix})
    X=W.d[sym][['open','high','low','close']].copy(); X.index=pd.DatetimeIndex(X.index).normalize(); return X
R.yahoo=yh
NOT={'US500':1027,'USTEC':1353,'UK100':730,'JP225':1200,'FR40':485,'US30':1000,'AUS200':1000,'HK50':1000,'STOXX50':1000}
POOL=[(r,m) for r in ('wr10','down3','down3q') for m in NOT]+[('tom','US500'),('wvf','US500'),('cvr3','US500'),('cvr3','USTEC')]
T={}
for rule,m in POOL:
    s,cp=R.MK[m]
    try: x=R.bot(m,s,cp,rule=rule,notional=NOT[m])
    except Exception as e: print('skip',rule,m,e); continue
    T[(rule,m)]=pd.DataFrame([(pd.Timestamp(t['closed']),t['pnl']) for t in x['trades']],columns=['date','pnl'])
def st(keys,a,b):
    q=pd.concat([T[k] for k in keys]); q=q[(q.date>=a)&(q.date<b)].groupby('date').pnl.sum().sort_index(); y=(min(pd.Timestamp(b),pd.Timestamp('2026-12-05'))-pd.Timestamp(a)).days/365; eq=q.cumsum()
    return q.sum()/y, (eq-eq.cummax()).min() if len(q) else 0
for k in []: p,d=st([k],'2012','2024'); p0,d0=st([k],'2000','2012'); print(f'{k}: 2012-23 {p:+.0f}/yr dd{d:.0f} | 2000-11 {p0:+.0f} dd{d0:.0f}')
# greedy v2: up to 8 legs, each step add the leg giving the best 2012-23 profit/drop, caps: 2012-23 drop < CAP, 2000-11 drop < 400; stop when profit/drop stops improving
cand=[k for k in T if st([k],'2012','2024')[0]>0]
def ratio(keys):
    p,d=st(keys,'2012','2024'); _,d0=st(keys,'2000','2012'); return None if (d<-CAP or d0<-400) else (p/max(-d,50),p)
RES={}
for CAP in (300,400):
    sel=[]
    while len(sel)<8:
        opts=[(ratio(sel+[k]),k) for k in cand if k not in sel]; opts=[(r,k) for r,k in opts if r]
        if not opts: break
        r,k=max(opts,key=lambda x:x[0][0])
        if sel and r[0]<ratio(sel)[0]*0.97 and r[1]<=ratio(sel)[1]: break
        sel.append(k)
    RES[CAP]=sel
MIXA=[('wr10','US500'),('down3q','US500'),('down3','USTEC'),('down3','UK100'),('down3','JP225'),('down3','FR40'),('tom','US500')]
for lab,keys in (('Mix A',MIXA),('Re-pick cap300',RES[300]),('Re-pick cap400',RES[400])):
    o=[f'{a}-{b}: {st(keys,a,b)[0]:+.0f}/yr dd{st(keys,a,b)[1]:.0f}' for a,b in (('2000','2012'),('2012','2024'),('2024','2027'))]
    print(lab,keys,'\n   ',' | '.join(o))

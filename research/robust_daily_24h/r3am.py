# Round 33: candidate vs Mix A on the same daily Yahoo paper logic (robust_dip_paper.bot with full 1990-2026 history), gap fills on/off. Closed-trade $/yr and worst drop per era.
import os, sys, numpy as np, pandas as pd, wsearch as W
sys.path.insert(0,'/tmp/claude-0/par'); os.environ['RD_DECPX']='0'; os.environ['RD_START']='1990-06-01'
import importlib
SYM={'^GSPC':'^GSPC','^NDX':'^NDX','^FTSE':'^FTSE','^N225':'^N225','^FCHI':'^FCHI','^AXJO':'^AXJO','^HSI':'^HSI','^GDAXI':'^GDAXI'}
def run(gap):
    os.environ['RD_GAPFILL']='1' if gap else '0'
    import robust_dip_paper as R; R=importlib.reload(R)
    def yh(sym):
        X=(W.d[sym] if sym in W.d else None)
        if sym=='^VIX': return pd.DataFrame({'close':W.vix})
        X=X[['open','high','low','close']].copy(); X.index=pd.DatetimeIndex(X.index).normalize(); return X
    R.yahoo=yh
    NOT={'US500':1027,'USTEC':1353,'UK100':730,'JP225':1200,'FR40':485}
    MIX=[('wr10','US500'),('down3q','US500'),('down3','USTEC'),('down3','UK100'),('down3','JP225'),('down3','FR40'),('tom','US500')]
    tr=[]
    for rule,n in MIX:
        s,cp=R.MK[n]; x=R.bot(n,s,cp,rule=rule,notional=NOT[n]); tr+=[(pd.Timestamp(t['closed']),t['pnl'],rule,n) for t in x['trades']]
    return pd.DataFrame(tr,columns=['date','pnl','rule','m'])
def st(T,lab):
    s=T.groupby('date').pnl.sum().sort_index(); o=[]
    for a,b,y in (('1990','2012',21.6),('2012','2020',8),('2020','2024',4),('2024','2027',2.9)):
        q=s[(s.index>=a)&(s.index<b)]; eq=q.cumsum(); t=T[(T.date>=a)&(T.date<b)]
        o.append(f'{q.sum()/y:+.0f}/yr dd{(eq-eq.cummax()).min():.0f} w{(t.pnl>0).mean():.2f} {len(t)/y:.0f}tr/yr')
    print(f'{lab:22s}',' | '.join(o),flush=True)
for gap in (False,True):
    MA=run(gap); st(MA,f'Mix A gap={gap}')
    src=open('r3ah.py').read()
    if gap: src=src.replace("""            if l<=ent-3*a: px=ent-3*a
            elif h>=ent+tpm*a: px=ent+tpm*a""","""            o_=X.open.iloc[i]
            if i>0 and o_!=X.close.iloc[i-1] and o_<=ent-3*a: px=o_
            elif i>0 and o_!=X.close.iloc[i-1] and o_>=ent+tpm*a: px=o_
            elif l<=ent-3*a: px=ent-3*a
            elif h>=ent+tpm*a: px=ent+tpm*a""")
    g={}; exec(src.split("T=pd.DataFrame(tr")[0],g); CA=pd.DataFrame(g['tr'],columns=['date','pnl']); st(CA,f'candidate gap={gap}')
    B=pd.concat([MA[['date','pnl']].assign(pnl=MA.pnl*0.5),CA.assign(pnl=CA.pnl*0.5)]); st(B,f'50/50 blend gap={gap}')

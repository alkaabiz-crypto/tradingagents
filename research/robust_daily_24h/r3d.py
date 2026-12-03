# Run 3 round 3: frozen 3-down quick (TP 0.3/0.4, stop 3) on commodity ETFs (US-listed, exchange-local dates), 0.05% cost, $1,000 notional.
import numpy as np, pandas as pd, os, time, wetf, wsearch as W, sigs
L='GLD SLV USO UNG CPER DBA DBC PPLT PALL WEAT CORN DBB GDX XME URA'.split()
if os.path.exists('cmd_etf.pkl'): E=pd.read_pickle('cmd_etf.pkl')
else:
    E={}
    for s in L:
        try: E[s]=wetf.y(s); time.sleep(0.5)
        except Exception as e: print('fail',s,e)
    pd.to_pickle(E,'cmd_etf.pkl')
for tp in (0.3,0.4):
    rows=[]
    for s,X in E.items():
        R=wetf.trades(X,('downN',3),tp); R['date']=pd.DatetimeIndex(R.date); rr=[wetf.trades(X,('downN',3),tp,placebo=70+k) for k in range(10)]
        for a,b in (('1999','2012'),('2012','2024'),('2024','2027')):
            q=R[(R.date>=a)&(R.date<b)]; qr=[pd.DataFrame(x).assign(date=pd.DatetimeIndex(x.date)).pipe(lambda z:z[(z.date>=a)&(z.date<b)]).pnl.sum() for x in rr]
            if len(q): rows.append((s,a,len(q),(q.pnl>0).mean(),q.pnl.sum(),np.median(qr)))
    T=pd.DataFrame(rows,columns=['etf','era','n','win','pnl','rnd'])
    for era in ('1999','2012','2024'):
        q=T[T.era==era]; print(f'TP{tp} {era}+: positive {int((q.pnl>0).sum())}/{len(q)}, beats random {int((q.pnl>q.rnd).sum())}/{len(q)}, median win {q.win.median():.2f}, total ${q.pnl.sum():.0f} vs random ${q.rnd.sum():.0f}',flush=True)
    print(T[T.era=='2012'][['etf','n','win','pnl','rnd']].round(2).to_string())

# Round 53: HALAL Mix A (cash ETF, long only). Rules frozen from Mix A: wr10<-80 TP0.8 ATR exit close>prior high; 3-down quick TP0.3; 3-down TP0.8; stop 3 ATR, max 10 days; TOM (buy last day close, sell 3rd day close). All need close>200-day.
# $1k cash: 4 sleeves of $250. Fee $1/order (IBKR fixed min) + 0.05% spread. Entry at signal-day close (official close; real fill near close), TP/stop on daily H/L with gap fill at open.
# SPUS 2020+ / HLAL 2019+ (halal). SPY 1993-2018 and QQQ 1999-2018 = NON-halal proxies for older years only. Placebo: random days, same count.
import numpy as np, pandas as pd
E=pd.read_pickle('halal_etf.pkl'); import os; SL=float(os.environ.get("SL","250")); FEE=float(os.environ.get("FEE","1.0")); SP=5e-4
def sig(d,r):
    c,h,l=d.close,d.high,d.low; up=c>c.rolling(200).mean()
    if r=='wr10': hh=h.rolling(10).max(); ll=l.rolling(10).min(); s=(hh-c)/(hh-ll)*-100<-80
    else: s=(c<c.shift()).rolling(3).sum()==3
    return (s&up).fillna(False).values
def run(d,r,tp,pl=None):
    o,h,l,c=d.open.values,d.high.values,d.low.values,d.close.values; a=(d.high-d.low).rolling(14).mean().values
    if r=='tom':
        m=d.index.to_period('M'); last=np.r_[m[1:]!=m[:-1],False]; s=last&(d.close>d.close.rolling(200).mean()).values
    else: s=sig(d,r)
    if pl is not None: rng=np.random.default_rng(pl); s2=np.zeros(len(s),bool); s2[rng.choice(np.arange(200,len(s)-11),s.sum(),replace=False)]=True; s=s2
    out=[];i=200
    while i<len(c)-11:
        if s[i]:
            e=c[i]; q=SL/e; x=None
            if r=='tom': j=i+3; x=c[j]
            else:
                T=e+tp*a[i]; S=e-3*a[i]
                for j in range(i+1,i+11):
                    if o[j]>=T or o[j]<=S: x=o[j]; break
                    if l[j]<=S: x=S; break
                    if h[j]>=T: x=T; break
                    if r=='wr10' and c[j]>h[j-1]: x=c[j]; break
                if x is None: x=c[j]
            out.append((d.index[j],q*(x-e)-2*FEE-SP*SL)); i=j
        i+=1
    return pd.DataFrame(out,columns=['date','pnl'])
RULES=[('wr10',0.8),('down3q',0.3),('down3',0.8),('tom',0)]
def mix(d,pl=None): return pd.concat([run(d,r if r!='down3q' else 'down3',tp,pl) .assign(rule=r) for r,tp in RULES])
def st(lab,T,a,b):
    q=T[(T.date>=a)&(T.date<b)].sort_values('date'); y=(min(pd.Timestamp(b),pd.Timestamp('2026-12-05'))-pd.Timestamp(a)).days/365; cc=q.pnl.cumsum()
    return f'{lab}: n{len(q)} w{(q.pnl>0).mean():.2f} {q.pnl.sum()/y:+.0f}/yr dd{(cc-cc.cummax()).min():.0f}'
def hold(d,a,b):
    x=d.adj[(d.index>=a)&(d.index<b)]; v=1000*x/x.iloc[0]; y=(x.index[-1]-x.index[0]).days/365; return f'hold: {(v.iloc[-1]-1000)/y:+.0f}/yr dd{(v-v.cummax()).min():.0f}'
for s,spans in (('SPY',(('1993','2012'),('2012','2024'),('2024','2027'))),('QQQ',(('2000','2012'),('2012','2024'),('2024','2027'))),('SPUS',(('2020','2024'),('2024','2027'))),('HLAL',(('2019-07','2024'),('2024','2027')))):
    d=E[s]; M=mix(d)
    for a,b in spans:
        print(s,a,b,'|',st('mix',M,a,b),'|',' '.join(st(f'rand{k}',mix(d,900+k),a,b).split(': ')[1].split(' ')[2] for k in range(3)),'(rand /yr) |',hold(d,a,b),flush=True)
    for r in ('wr10','down3q','down3','tom'): print('   ',r,st('all',M[M.rule==r],'2019','2027'))

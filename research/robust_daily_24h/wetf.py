# Run 2: frozen check of the 3-down rules on 34 unseen US-listed ETFs (sector, country, size). Not tradable on Exness; robustness only.
import numpy as np, pandas as pd, time, sys, os, urllib.parse, json, urllib.request, wsearch as W, sigs
def y(sym):
    u=f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(sym)}?interval=1d&period1=0&period2=1800000000"
    r=json.load(urllib.request.urlopen(urllib.request.Request(u,headers={"User-Agent":"Mozilla/5.0"}),timeout=60))["chart"]["result"][0]
    q=r["indicators"]["quote"][0]; off=r['meta'].get('gmtoffset',0)
    idx=(pd.to_datetime(np.array(r["timestamp"])+off,unit="s")).normalize()
    D=pd.DataFrame({k:q[k] for k in ("open","high","low","close")},index=idx).dropna(); return D[~D.index.duplicated(keep='last')]
ETF='XLB XLE XLF XLI XLK XLP XLU XLV XLY EWG EWC EWZ EWY EWT EWS EWP EWI EWL EWD EWN EWW EZA EWK EWO IJR MDY EEM EFA VGK ILF EWM THD EPP SMH'.split()
if os.path.exists('etf.pkl'): E=pd.read_pickle('etf.pkl')
else:
    E={}
    for s in ETF:
        try: E[s]=y(s); time.sleep(0.5)
        except Exception as e: print('fail',s,e)
    pd.to_pickle(E,'etf.pkl')
def trades(X,spec,tp,placebo=None):
    D=X.rename(columns=str.title); s=sigs.make(spec,D,None)
    if placebo is not None:
        up=(D.Close>D.Close.rolling(200).mean()).values; rng=np.random.default_rng(placebo); k=int(s.sum()); s=np.zeros(len(s)); s[rng.choice(np.where(up)[0],k,replace=False)]=1
    px=X.close.iloc[-1]; lot=1000/px; cost=0.0003*px
    b=dict(sig='pre',sigarr=s,dirm='long',win='once',step=1.0,stepm=1.0,ne=0,lots=[lot],tp=tp,stop=3.0,exit='none',addm=1,spread=cost*0.75,slip=cost*0.25)
    r,R=W.dcad.replay(X,b,W.vix,start='1999-01-01',end='2027-01-01',path='high_first'); return R
if __name__=="__main__":
    for spec,tp in ((('downN',3),0.3),(('downN',3),0.8)):
        rows=[]
        for s,X in E.items():
            R=trades(X,spec,tp); R['date']=pd.DatetimeIndex(R.date)
            rr=[trades(X,spec,tp,placebo=50+k).pnl.sum() for k in range(10)]
            for a,b in (('1999','2012'),('2012','2024'),('2024','2027')):
                q=R[(R.date>=a)&(R.date<b)]; rows.append((s,a,len(q),(q.pnl>0).mean(),q.pnl.sum()))
            rows.append((s,'beat_random',0,0,float(R.pnl.sum()>np.median(rr))))
        T=pd.DataFrame(rows,columns=['etf','era','n','win','pnl'])
        print(spec,'TP',tp)
        for era in ('1999','2012','2024'):
            q=T[T.era==era]; q=q[q.n>0]; print(f'  era {era}+: positive {int((q.pnl>0).sum())}/{len(q)}, median win {q.win.median():.2f}, total ${q.pnl.sum():.0f}')
        print('  beats random-day median (whole period):',int(T[T.era=="beat_random"].pnl.sum()),'/',len(E),flush=True)

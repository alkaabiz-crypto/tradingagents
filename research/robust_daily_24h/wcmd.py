import json,urllib.request,pandas as pd,numpy as np,wsearch as W,time
def y(sym):
    u=f"https://query1.finance.yahoo.com/v8/finance/chart/{sym}?interval=1d&period1=0&period2=1800000000"
    r=json.load(urllib.request.urlopen(urllib.request.Request(u,headers={"User-Agent":"Mozilla/5.0"}),timeout=60))["chart"]["result"][0]
    q=r["indicators"]["quote"][0]; idx=pd.to_datetime(np.array(r["timestamp"])+r['meta'].get('gmtoffset',0),unit='s').normalize()
    D=pd.DataFrame({k:q[k] for k in ("open","high","low","close")},index=idx).dropna(); D=D[~D.index.duplicated(keep='last')]; return D[D.index.dayofweek<5]
# 2nd source: histdata 1-min (DST-fixed) daily closes at 17:00 NY
H={'GC=F':'XAUUSD','EURUSD=X':'EURUSD','GBPUSD=X':'GBPUSD','JPY=X':'USDJPY','BZ=F':'BCOUSD'}
COST={'GC=F':0.25,'SI=F':0.03,'CL=F':0.05,'BZ=F':0.05,'EURUSD=X':0.00014,'GBPUSD=X':0.00017,'JPY=X':0.02,'AUDUSD=X':0.00016,'CAD=X':0.0002,'CHF=X':0.0002,'NZDUSD=X':0.0002,'EURJPY=X':0.025,'GBPJPY=X':0.035}
res={}
for s,c in COST.items():
    X=y(s); time.sleep(0.5); X=X[X.high>X.low]
    chk=''
    if s in H:
        m=pd.read_pickle(f'/home/user/hd/vp/{H[s]}.pkl'); m.index=pd.DatetimeIndex(m.index)
        ny=m.index.tz_localize('UTC').tz_convert('America/New_York') if m.index.tz is None else m.index.tz_convert('America/New_York')
        lab=(ny.tz_localize(None)+pd.Timedelta(hours=7)).normalize(); dc=m.groupby(lab)['c' if 'c' in m else 'close'].last()
        a=X.close.pct_change(); j=pd.concat([a.shift(L) for L in (-1,0,1)]+[dc.pct_change()],axis=1).dropna(); chk={L:round(j.iloc[:,k].corr(j.iloc[:,3]),2) for k,L in enumerate((-1,0,1))}
    px=X.close.iloc[-1]; lot=1000/px
    b=W.bdict(*W.GRID[4242],X,lot=lot,spread=c*0.8,slip=c*0.2); st=str((X.index[0]+pd.Timedelta(days=400)).date())
    out=[]
    for p in ('natural','high_first'):
        r,R=W.dcad.replay(X,b,W.vix,start=st,end='2026-11-14',path=p); R['date']=pd.DatetimeIndex(R.date); out.append([W.stats(R,a,e) for a,e in (('2000-01-01','2012-01-01'),('2012-01-01','2024-01-01'),('2024-01-01','2026-12-01'))])
    print(s,X.index[0].date(),'2nd-source corr by lag',chk,'| pre2012 / 2012-23 / 2024+ (worst path):',[(min(o[k][2] for o in out),min(o[k][3] for o in out),out[0][k][1]) for k in range(3)],flush=True)

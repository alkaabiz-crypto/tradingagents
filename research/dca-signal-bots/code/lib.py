import numpy as np
from eng import run
COST={'SPXUSD':(0.40,0.10,1.0,0.14),'NSXUSD':(1.12,0.30,1.0,0.05),'XAUUSD':(0.20,0.05,100.0,0.01),
      'EURUSD':(0.00012,0.00002,100000.0,0.01),'BCOUSD':(0.04,0.01,1000.0,0.01),'BTC':(6.40,2.0,1.0,0.01)}
NAME={'SPXUSD':'US500','NSXUSD':'USTEC','XAUUSD':'Gold','EURUSD':'EURUSD','BCOUSD':'UKOIL','BTC':'BTC'}
SIGS=['ibs','low10','wr2','rsi2','connorsR3','candle_rev','candle_rev_trend','candle_brain','rsi14','boll','macd_trend','sma_trend','ema10_pull','nr4']
GRID=dict(dirm=['both','long','short'],win=['once','day'],step=[0.15,0.25,0.4,0.6,1.0],stepm=[1.0,1.5],nextra=[0,1,2,3,4],
          am=[1.0,1.5,2.0],tp=[0.05,0.1,0.2,0.3,0.5],stop=[0.0,0.75,1.5,3.0],exit=['none','sigoff','nextdec','5day'],addm=[0,1])
M={}; P=None
def init(p):
    global M,P
    P=p; M.clear(); M.update(dict(np.load(f'm_{p}.npz')))
    M['valid']=M['di']>=0; M['dic']=np.clip(M['di'],0,None)
    M['dec0']=M['valid']&(M['since']==0)
def idx(a): return int(np.searchsorted(M['t'],np.datetime64(a,'m').astype(np.int64)))
def lots(n,am):
    L0=COST[P][3]; L=np.zeros(10)
    for j in range(n+1): L[j]=max(L0,np.round(L0*am**j/0.01)*0.01)
    return L
def daily(sig): return M['D_'+sig].copy()
def minute_sig(sig,dsig,dirm):
    ds=dsig.copy()
    if dirm=='long': ds[ds<0]=0
    if dirm=='short': ds[ds>0]=0
    if sig=='nr4':
        # day after an NR4 day: start in the breakout direction of that day's high/low
        di=M['dic']; prev=di  # the decision belongs to day di; NR4 measured on day di, breakout on following session
        H=M['dH'][di]; L=M['dL'][di]; m=(M['valid'])&(dsig[di]!=0)
        c1=np.r_[M['c'][0],M['c'][:-1]]
        s=np.where(m&(c1>H),1.0,np.where(m&(c1<L),-1.0,0.0))
        if dirm=='long': s[s<0]=0
        if dirm=='short': s[s>0]=0
        # coin/flip handled by multiplying with day sign
        return s*np.where(dsig[di]!=0,np.sign(dsig[di]),0)
    return np.where(M['valid'],ds[M['dic']],0.0)
def arrays(cfg,dsig=None):
    sig,dirm,win,step,stepm,nextra,am,tp,stop,exit,addm=cfg
    if dsig is None: dsig=daily(sig)
    s=minute_sig(sig,dsig,dirm)
    allow=M['valid']&((M['since']<5) if win=='once' else True)
    if sig=='nr4': allow=M['valid']  # breakout can happen any time in the session
    if exit=='sigoff': eL=M['dec0']&M['exL_d'][M['dic']]; eS=M['dec0']&M['exS_d'][M['dic']]
    elif exit=='nextdec': eL=M['dec0']; eS=M['dec0']
    else: eL=np.zeros(len(s),np.bool_); eS=eL
    mh=7200 if exit=='5day' else 0
    return s,np.asarray(allow,np.bool_)&np.ones(len(s),np.bool_),eL,eS,mh
def one(cfg,a,b,dsig=None,cap=3000.0,spmult=1.0,nrec=0):
    sig,dirm,win,step,stepm,nextra,am,tp,stop,exit,addm=cfg
    s,allow,eL,eS,mh=arrays(cfg,dsig)
    sp,sl,cs,L0=COST[P]; rec=np.zeros((max(nrec,1),4))
    r=run(M['o'],M['h'],M['l'],M['c'],s,allow,M['trend'],eL,eS,M['atr'],idx(a),idx(b),step,stepm,lots(nextra,am),nextra,tp,stop,mh,cs,sp*spmult,sl,cap,rec,addm)
    return (r,rec[:r[6]]) if nrec else r
def coin_d(sig,seed):
    d=daily(sig); r=np.random.default_rng(seed); return np.where(d!=0,r.choice([-1.0,1.0],len(d)),0.0)
def rand_d(sig,seed):
    d=daily(sig); ok=np.where(M['atr_d']>0)[0]; r=np.random.default_rng(1000+seed); out=np.zeros_like(d)
    out[ok]=d[ok][r.permutation(len(ok))]; return out

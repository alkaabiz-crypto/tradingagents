import numpy as np
from eng import run
COST={'SPXUSD':(0.40,0.10,1.0,0.14),'NSXUSD':(1.12,0.30,1.0,0.05),'XAUUSD':(0.20,0.05,100.0,0.01),
      'EURUSD':(0.00012,0.00002,100000.0,0.01),'BCOUSD':(0.04,0.01,1000.0,0.01),'BTC':(6.40,2.0,1.0,0.01),
      'GRXEUR':(1.5,0.5,1.10,0.1),'UKXGBP':(1.2,0.4,1.27,0.1),'JPXJPY':(8.0,3.0,1/150,3.0),'XAGUSD':(0.025,0.005,5000.0,0.01),'ETH':(1.5,0.5,1.0,0.1),'WTIUSD':(0.03,0.01,1000.0,0.01),'GBPUSD':(0.00015,0.00002,100000.0,0.01),'USDJPY':(0.014,0.002,100000.0/150,0.01),'AUDUSD':(0.00014,0.00002,100000.0,0.01)}
NAME={'GBPUSD':'GBPUSD','USDJPY':'USDJPY','AUDUSD':'AUDUSD','WTIUSD':'USOIL','GRXEUR':'GER40','UKXGBP':'UK100','JPXJPY':'JP225','XAGUSD':'Silver','ETH':'ETH','SPXUSD':'US500','NSXUSD':'USTEC','XAUUSD':'Gold','EURUSD':'EURUSD','BCOUSD':'UKOIL','BTC':'BTC'}
CAL=['overnight','turn_tue','fri_dip','tom','mid_short']
GAP=['gap10','gap25','gap50','gap25t','gap50t']
NEW=['ibs10','ibs_any','wr10','rsi3','down3','low5','gapdn','ibs_rsi2']
SIGS=['ibs','low10','wr2','rsi2','connorsR3','candle_rev','candle_rev_trend','candle_brain','rsi14','boll','macd_trend','sma_trend','ema10_pull','nr4']
GRID=dict(dirm=['both','long','short'],win=['once','day'],step=[0.15,0.25,0.4,0.6,1.0],stepm=[1.0,1.5],nextra=[0,1,2,3,4],
          am=[1.0,1.5,2.0],tp=[0.05,0.1,0.2,0.3,0.5],stop=[0.0,0.75,1.5,3.0],exit=['none','sigoff','nextdec','5day','eod'],addm=[0,1])
COST.update({'ETXEUR':(1.5,0.5,1.10,0.1),'FRXEUR':(1.2,0.4,1.10,0.1),'AUXAUD':(1.5,0.5,0.66,0.1),'HKXHKD':(8.0,3.0,0.128,1.0)}); NAME.update({'ETXEUR':'STOXX50','FRXEUR':'FRA40','AUXAUD':'AUS200','HKXHKD':'HK50'})
for _k in ['SPXUSD','NSXUSD']: COST[_k+'E']=COST[_k]; NAME[_k+'E']=NAME[_k]+' 15:25'
for _k in ['SPXUSD','NSXUSD','GRXEUR','UKXGBP']: COST[_k+'O']=COST[_k]; NAME[_k+'O']=NAME[_k]+' open'
for _k in ['SPXUSD','NSXUSD','XAUUSD','BTC','EURUSD','GRXEUR','UKXGBP','ETH','GBPUSD','USDJPY','AUDUSD']:
    for _tf in ['1h','4h']: COST[_k+'_'+_tf]=COST[_k]; NAME[_k+'_'+_tf]=NAME[_k]+' '+_tf
STK=['AAPL','MSFT','NVDA','AMZN','GOOGL','META','TSLA','NFLX','AMD','JPM','SPY','QQQ']
for _k in STK: NAME[_k]=_k+' (Exness stock CFD)'
# Exness Standard stock CFD (UNVERIFIED, Exness spec page not reachable): 1 share per lot, min lot 1, lot step 1,
# spread 0.05% of price, slippage 0.02% of price, both taken at today's price (baskets are scaled to today's price).
SPREAD_PCT=0.0005; SLIP_PCT=0.0002
TF=['ibs','ibs10','rsi2','rsi3','low5','down3']
M={}; P=None
def init(p):
    global M,P
    P=p; M.clear(); M.update(dict(np.load(f'm_{p}.npz')))
    import os
    if os.path.exists(f'b2_{p}.npz'): M.update(dict(np.load(f'b2_{p}.npz')))
    M['valid']=M['di']>=0; M['dic']=np.clip(M['di'],0,None)
    M['dec0']=M['valid']&(M['since']==0)
    # price-level scaling: every basket is sized as if at today's price (so 2012 $ moves count like 2026 $ moves)
    M['scl']=np.ascontiguousarray(M['c'][-1]/M['c'])
    if p in STK: COST[p]=(SPREAD_PCT*M['c'][-1],SLIP_PCT*M['c'][-1],1.0,1.0)
def idx(a): return int(np.searchsorted(M['t'],np.datetime64(a,'m').astype(np.int64)))
def lots(n,am):
    L0=COST[P][3]; L=np.zeros(10)
    stp=1.0 if P in STK else 0.01  # stock CFDs trade whole shares
    for j in range(n+1): L[j]=max(L0,np.round(L0*am**j/stp)*stp)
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
    mh=7200 if exit=='5day' else (390 if exit=='eod' else (1000 if exit=='nextopen' else (2000 if exit=='2day' else 0)))
    return s,np.asarray(allow,np.bool_)&np.ones(len(s),np.bool_),eL,eS,mh
def one(cfg,a,b,dsig=None,cap=3000.0,spmult=1.0,nrec=0):
    sig,dirm,win,step,stepm,nextra,am,tp,stop,exit,addm=cfg
    s,allow,eL,eS,mh=arrays(cfg,dsig)
    sp,sl,cs,L0=COST[P]; rec=np.zeros((max(nrec,1),4))
    r=run(M['o'],M['h'],M['l'],M['c'],s,allow,M['trend'],eL,eS,M['atr'],idx(a),idx(b),step,stepm,lots(nextra,am),nextra,tp,stop,mh,cs,sp*spmult,sl,cap,rec,M['scl'],addm)
    return (r,rec[:r[6]]) if nrec else r
def coin_d(sig,seed):
    d=daily(sig); r=np.random.default_rng(seed); return np.where(d!=0,r.choice([-1.0,1.0],len(d)),0.0)
def rand_d(sig,seed):
    d=daily(sig); ok=np.where(M['atr_d']>0)[0]; r=np.random.default_rng(1000+seed); out=np.zeros_like(d)
    out[ok]=d[ok][r.permutation(len(ok))]; return out

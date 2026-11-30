# Candle brain v2 + oil brain as skip-filters for the passing DCA bots. Walk-forward, no look-ahead:
# candle features use the signal day's own cash bar (known at 15:56 NY decision); oil/macro features are lagged 1 day.
import numpy as np, pandas as pd, sys, lib, lib2, warnings
sys.path.insert(0, '/home/user/ta_sju'); warnings.filterwarnings('ignore')
from tradingagents.analytics.candles import detect_patterns, candle_features
from tradingagents.analytics.oil import oil_features
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import GradientBoostingClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from multiprocessing import Pool
def wr_sig(n,thr,M):
    h,l,c=pd.Series(M['dH']),pd.Series(M['dL']),pd.Series(M['dC']); s200=c.rolling(200).mean(); up=(c>s200).values; dn=(c<s200).values
    wr=((h.rolling(n).max()-c)/(h.rolling(n).max()-l.rolling(n).min()).replace(0,np.nan)*-100).values
    return np.nan_to_num(np.where((wr<-thr)&up,1.,np.where((wr>-(100-thr))&dn,-1.,0.)))
BOTS={'US500 %R2-80 calm':('SPXUSD',('wr',2,80),('wr2','both','once',.15,1.0,2,1.5,.5,3.0,'sigoff',0),'calm'),
      'US500 %R2-80 calm 5-day':('SPXUSD',('wr',2,80),('wr2','both','once',.6,1.5,1,2.0,.5,3.0,'5day',0),'calm'),
      'USTEC %R5-90 calm':('NSXUSD',('wr',5,90),('wr2','long','day',.6,1.0,1,2.0,.3,1.5,'none',1),'calm'),
      'US500 IBS long':('SPXUSD',('ibs',),('ibs','long','once',.25,1.5,2,1.0,.5,0.0,'sigoff',0),'none'),
      'US500 IBS<0.1 all-day':('SPXUSD',('ibs10',),('ibs10','long','day',.4,1.0,1,2.0,.5,3.0,'5day',1),'none')}
def oilx(dates):
    fr={k:pd.read_csv(f'oil/{k}.csv',index_col=0,parse_dates=True) for k in ['wti','brent','rbob','ho','uso','ovx','usdcad','xle']}
    f=oil_features(fr).drop(columns=['wti','weekday','eia_day'],errors='ignore')
    mac={}
    for k in ['vix','dxy','tnx','gold']:
        c=pd.read_csv(f'oil/{k}.csv',index_col=0,parse_dates=True).Close; mac[k+'_r5']=c.pct_change(5); mac[k+'_z20']=(c-c.rolling(20).mean())/c.rolling(20).std()
    mac['vix_lvl']=pd.read_csv('oil/vix.csv',index_col=0,parse_dates=True).Close
    f=f.join(pd.DataFrame(mac),how='outer').ffill(limit=3)
    f=f.shift(1)  # lag 1 trading row: only yesterday's settled values are used
    return f.reindex(dates,method='ffill')
def feats(M):
    dates=pd.to_datetime(M['dates'],unit='D'); D=pd.DataFrame({'Open':M['dO'],'High':M['dH'],'Low':M['dL'],'Close':M['dC']},index=dates)
    cf=candle_features(D).astype(float); pt=detect_patterns(D).astype(float).add_prefix('p_')
    c=D.Close; x=pd.DataFrame(index=dates)
    x['r1']=c.pct_change(); x['r5']=c.pct_change(5); x['r20']=c.pct_change(20); x['d200']=c/c.rolling(200).mean()-1; x['d50']=c/c.rolling(50).mean()-1
    x['dow']=dates.dayofweek; x['br']=M['D_candle_brain']
    F=pd.concat([cf,pt,x,oilx(dates)],axis=1); return F.replace([np.inf,-np.inf],np.nan)
def setup(name):
    P,sg,cfg,filt=BOTS[name]; lib2.init(P); M=lib.M
    base=wr_sig(sg[1],sg[2],M) if sg[0]=='wr' else lib.daily(sg[0]).astype(float)
    if cfg[1]=='long': base=np.where(base>0,base,0.)
    return P,cfg,filt,base,M
def R(cfg,filt,base,a,b,nrec=0): return lib2.one(cfg,a,b,(None,0,0,0,'none',filt),base=base,nrec=nrec)
def stat(cfg,filt,base):
    p=R(cfg,filt,base,'2012-01-01','2024-01-01'); q=R(cfg,filt,base,'2024-01-01','2026-12-01'); return p[0],p[1],q[0],q[1],p[2],q[2]
RULES={'ovx_high':lambda F:F.ovx_pct_rank>0.8,'ovx_spike':lambda F:F.ovx_vs_20d>0.2,'oil_shock_up':lambda F:F.wti_ret_5d>0.08,'oil_crash':lambda F:F.wti_ret_5d<-0.08,
 'oil_downtrend':lambda F:(F.wti_vs_sma200<0)&(F.wti_vs_sma50<0),'oil_vol_high':lambda F:F.wti_vol_20d>F.wti_vol_20d.rolling(252,min_periods=60).quantile(0.8),
 'crack_poor':lambda F:F.crack_321_z252<-1,'vix_spike':lambda F:F.vix_z20>2,'vix_high':lambda F:F.vix_lvl>25,'dxy_up':lambda F:F.dxy_r5>0.015,'tnx_up':lambda F:F.tnx_r5>0.06,
 'bear_marubozu':lambda F:F.p_bear_marubozu>0,'wide_range':lambda F:F.p_wide_range>0,'three_crows':lambda F:F.p_three_black_crows>0,'close_low':lambda F:F.p_close_near_low>0,
 'outside_down':lambda F:F.p_outside_down>0,'brain_bear':lambda F:F.br<0,'no_brain_bull':lambda F:F.br<=0,'gap_down_big':lambda F:F.gap_atr<-1,'at_20d_low':lambda F:F.at_20d_low>0,
 'r5_deep':lambda F:F.r5<-0.03,'d200_near':lambda F:F.d200<0.02,'monday':lambda F:F.dow==0,'friday':lambda F:F.dow==4,'not_hammer':lambda F:(F.p_hammer==0)&(F.p_bull_engulfing==0)&(F.p_key_reversal_up==0)}
def ml_mask(name,base,M,F,kind,q):
    P,cfg,filt,_,_=setup(name) if False else (None,BOTS[name][2],BOTS[name][3],None,None)
    r,rec=R(cfg,filt,base,'2012-01-01','2026-12-01',nrec=20000)
    di=M['di'][rec[:,0].astype(int)]; xi=M['di'][rec[:,1].astype(int)]; y=(rec[:,2]>0).astype(int)
    years=pd.to_datetime(M['dates'],unit='D').year.values; X=F.values; keep=np.ones(len(base),bool)
    for Y in range(2016,2027):
        tr=years[xi]<Y; te=np.where((years==Y)&(base!=0))[0]
        if tr.sum()<60 or len(te)==0 or y[tr].min()==y[tr].max(): continue
        Xtr=np.nan_to_num(X[di[tr]]); mdl=make_pipeline(StandardScaler(),LogisticRegression(C=0.1,max_iter=500)) if kind=='lr' else GradientBoostingClassifier(n_estimators=150,max_depth=2,learning_rate=0.05,subsample=0.7,random_state=0)
        mdl.fit(Xtr,y[tr]); thr=np.quantile(mdl.predict_proba(Xtr)[:,1],q)
        keep[te]=mdl.predict_proba(np.nan_to_num(X[te]))[:,1]>=thr
    return keep
def job(args):
    name,kind,arg=args; P,cfg,filt,base,M=setup(name); F=feats(M)
    if kind=='rule': skip=RULES[arg](F).fillna(False).values; keep=~skip
    else: keep=ml_mask(name,base,M,F,kind,arg)
    nb=base*keep; s=stat(cfg,filt,nb); frac=1-(np.abs(nb)>0).sum()/max((np.abs(base)>0).sum(),1)
    rs=[]
    for k in range(8):
        rng=np.random.default_rng(k); idx=np.where(base!=0)[0]; dr=rng.choice(idx,int(round(frac*len(idx))),replace=False); rb=base.copy(); rb[dr]=0; rs.append(stat(cfg,filt,rb))
    rs=np.array(rs); b0=stat(cfg,filt,base)
    return dict(bot=name,kind=kind,arg=arg,skip=round(frac,2),pre=round(s[0]),pre_dd=round(s[1]),post=round(s[2]),post_dd=round(s[3]),
                base_pre=round(b0[0]),base_pre_dd=round(b0[1]),base_post=round(b0[2]),base_post_dd=round(b0[3]),
                rnd_pre='%.0f±%.0f'%(rs[:,0].mean(),rs[:,0].std()),rnd_post='%.0f±%.0f'%(rs[:,2].mean(),rs[:,2].std()),
                rnd_dd='%.0f/%.0f'%(rs[:,1].mean(),rs[:,3].mean()),
                beat=bool(frac>0 and s[0]>rs[:,0].mean()+2*rs[:,0].std() and s[2]>rs[:,2].mean()+1.5*rs[:,2].std()),
                better=bool(s[0]/max(s[1],50)>b0[0]/max(b0[1],50) and s[2]/max(s[3],50)>b0[2]/max(b0[3],50) and s[1]<=300 and s[3]<=300))
if __name__=='__main__':
    J=[(b,'rule',r) for b in BOTS for r in RULES]+[(b,k,q) for b in BOTS for k in ('lr','gb') for q in (0.15,0.3)]
    with Pool(4) as pool: O=pool.map(job,J,chunksize=1)
    O=pd.DataFrame(O); O.to_csv('res/brainlab.csv',index=False); pd.set_option('display.width',300)
    print('BRAINDONE', len(O),'beat&better',int((O.beat&O.better).sum()),flush=True); print(O[O.beat|O.better].to_string(),flush=True)

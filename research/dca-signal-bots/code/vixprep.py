# VIX features (CBOE official, cross-checked with Yahoo ^VIX). Only the PREVIOUS US day's VIX close is used for a decision on day d
# (VIX settles 16:15 NY, after the 15:56 US500 entry), so there is no look-ahead. Writes v_{P}.npz with D_vx* signals + F_* filters.
import numpy as np, pandas as pd, json, sys, lib
def cboe(s):
    d=pd.read_csv(f'vix/cboe_{s}.csv'); d.index=pd.to_datetime(d.DATE); return d.CLOSE.astype(float)
def yahoo(s):
    r=json.load(open(f'vix/y_{s}.json'))['chart']['result'][0]
    return pd.Series(r['indicators']['quote'][0]['close'],index=pd.to_datetime(r['timestamp'],unit='s').tz_localize('UTC').tz_convert('America/New_York').tz_localize(None).normalize()).dropna()
def rsi(c,n):
    d=c.diff(); up=d.clip(lower=0).ewm(alpha=1/n,adjust=False).mean(); dn=(-d.clip(upper=0)).ewm(alpha=1/n,adjust=False).mean(); return 100-100/(1+up/dn)
def audit():
    v=cboe('VIX'); y=yahoo('VIX'); j=pd.concat([v,y],axis=1,keys=['c','y']).dropna(); j=j['2012':]
    out={}
    for lag in (-1,0,1):
        out[lag]=round(float((j.c-j.y.shift(lag)).abs().median()),3)
    print('VIX CBOE vs Yahoo median |diff| by day shift',out,'days',len(j),'max diff lag0',round(float((j.c-j.y).abs().max()),2)); return out[0]<0.05 and out[0]<min(out[-1],out[1])
def feats():
    v=cboe('VIX'); v3=cboe('VIX3M').reindex(v.index).ffill()
    F=pd.DataFrame({'v':v,'ratio10':v/v.rolling(10).mean(),'term':v/v3,'rsi2':rsi(v,2),'pct':v.rolling(252).rank(pct=True),'chg':v.pct_change()})
    F['rev']=((F.ratio10.shift()>1.15)&(F.chg<-0.05)).astype(float)
    return F
def build(P):
    lib.init(P); M=lib.M; F=feats()
    days=pd.to_datetime(M['dates'],unit='D')
    # previous US trading day strictly before the decision day label
    pos=np.searchsorted(F.index.values,days.values,side='left')-1; ok=pos>=0; G=F.iloc[np.clip(pos,0,None)].reset_index(drop=True)
    c=pd.Series(M['dC']); up=(c>c.rolling(200).mean()).values
    out={}
    sig={'vx_spike':G.ratio10>1.2,'vx_rev':G.rev>0,'vx_rsi':G.rsi2>90,'vx_back':G.term>1.0,'vx_high':G.pct>0.8,'vx_low':G.pct<0.2}
    for k,s in sig.items():
        s=s.values&ok; out['D_'+k]=s.astype(float); out['D_'+k+'_t']=(s&up).astype(float)
    filt={'lvl20':G.v<20,'lvl25':G.v<25,'hi20':G.v>=20,'nospike':G.ratio10<1.1,'spike':G.ratio10>=1.1,'contango':G.term<1,'backw':G.term>=1,'vrsi_lo':G.rsi2<70,'vrsi_hi':G.rsi2>=70,'pct_lo':G.pct<0.7,'pct_hi':G.pct>=0.5}
    for k,s in filt.items(): out['F_'+k]=(s.values&ok).astype(float)
    np.savez(f'v_{P}.npz',**out); print(P,{k:int(v.sum()) for k,v in out.items() if k.startswith('D_') and not k.endswith('_t')})
if __name__=='__main__':
    print('AUDIT PASS',audit())
    for P in sys.argv[1:]: build(P)

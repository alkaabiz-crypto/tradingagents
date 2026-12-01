# Bigger-target bracket exits on the proven dip signals (tradingagents DCA signal family), single entry at the 15:59 NY close.
# Signals (known at the close of day d): IBS<0.2, IBS<0.1, Williams %R(5)<-90, RSI2<10, close at 10-day low, 3 down closes,
# Turnaround Tuesday (Monday down), each optionally with up200 trend / calm VIX(<20) filters.
# Exit: stop = s x ATR14, target = R x stop, max hold N sessions (time exit at close), gaps fill at the open.
import numpy as np, pandas as pd, sys, core, multiday
def sigs(B):
    D=B['D']; raw=D.c.values; h=D.h.values; l=D.l.values
    ibs=(raw-l)/np.maximum(h-l,1e-9); S={}
    hh=pd.Series(h).rolling(5).max().values; ll=pd.Series(l).rolling(5).min().values; wr=-100*(hh-raw)/np.maximum(hh-ll,1e-9)
    d=np.diff(raw,prepend=raw[0]); up=pd.Series(np.clip(d,0,None)).ewm(alpha=0.5,adjust=False).mean(); dn=pd.Series(np.clip(-d,0,None)).ewm(alpha=0.5,adjust=False).mean(); rsi2=(100-100/(1+up/np.maximum(dn,1e-9))).values
    lo10=pd.Series(l).rolling(10).min().values
    S['ibs20']=ibs<0.2; S['ibs10']=ibs<0.1; S['wr90']=wr<-90; S['rsi2_10']=rsi2<10; S['low10']=raw<=pd.Series(raw).rolling(10).min().values
    S['down3']=(d<0)&(np.roll(d,1)<0)&(np.roll(d,2)<0); S['tt']=(D.dow.values==0)&(d<0)
    up200=np.r_[D.up200.values[1:],False]; vix=np.r_[D.vix.values[1:],np.nan]
    out={}
    for k,v in S.items():
        out[k]=v; out[k+'+up200']=v&up200; out[k+'+calm']=v&(vix<20); out[k+'+up200+calm']=v&up200&(vix<20)
    return out
def run(p):
    B=core.build(p); D=B['D']; cst=sum(core.COST[p][:2]); yr=D.index.year.values; atr_t=np.r_[D.atr.values[1:],np.nan]
    ok=np.isfinite(atr_t)&(np.arange(len(D))<len(D)-1); rows=[]
    for name,m in sigs(B).items():
        d0=np.flatnonzero(m&ok)
        if len(d0)<60: continue
        for s in (0.3,0.5,0.75,1.0,1.5,2.0):
            for r in (0.5,0.75,1.0,1.5):
                for h in (1,2,3,5,10):
                    sv=atr_t[d0]*s
                    pnl,hold=multiday.simm(B['H'],B['L'],B['C'],B['O'],d0.astype(np.int64),np.ones(len(d0),np.int64),sv,sv*r,h,cst,B['scl'])
                    y=yr[d0]; row=[p,name,s,r,h]
                    for mm in (y>0,y<2024,y>=2024,y<2020,y>=2020):
                        row+=[mm.sum(),(pnl[mm]>0).mean(),pnl[mm].mean()]
                    rows.append(row)
    return rows
COLS=['mkt','signal','stop_atr','R','maxdays']+[f'{a}_{b}' for b in ('all','pre','post','a','b') for a in ('n','wr','avg')]
if __name__=='__main__':
    rows=[]
    for p in sys.argv[1:]: rows+=run(p); print(p,flush=True)
    R=pd.DataFrame(rows,columns=COLS); R.to_pickle('dipbr.pkl'); R['wr_min']=R[['wr_pre','wr_post','wr_a','wr_b']].min(axis=1); R['avg_min']=R[['avg_pre','avg_post','avg_a','avg_b']].min(axis=1)
    pd.set_option('display.width',250)
    for rr in (1.0,1.5):
        q=R[(R.R==rr)&(R.avg_min>0)].sort_values('wr_min',ascending=False); print('R',rr); print(q.head(12).round(2).to_string())

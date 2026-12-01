import pandas as pd, numpy as np, wsearch as W, wport2 as P2, sigs
d=W.d; MK=list(P2.ST)
idx=pd.bdate_range('1989-01-01','2026-12-01')
above=pd.DataFrame({m:(d[m].close>d[m].close.rolling(200).mean()).reindex(idx,method='ffill') for m in MK})
cnt=above.shift(1).sum(axis=1)   # known before today's close (yesterday's states, avoids timezone overlap)
vix=W.vix.copy(); vix.index=pd.DatetimeIndex(vix.index).normalize()
def run(m,filt,path='high_first'):
    X=d[m]; D=X.rename(columns=str.title); s=sigs.make(('wr',10,80),D,None)
    if filt: s=s*filt(D.index)
    px=X.close.iloc[-1]; lot=0.14*d['^GSPC'].close.iloc[-1]/px; cost=P2.CP[m]/100*px
    b=dict(sig='pre',sigarr=s,dirm='long',win='once',step=1.0,stepm=1.0,ne=0,lots=[lot],tp=0.8,stop=3.0,exit='sigoff',addm=1,spread=cost*0.75,slip=cost*0.25)
    r,R=W.dcad.replay(X,b,W.vix,start=P2.ST[m],end='2026-11-14',path=path); R['date']=pd.DatetimeIndex(R.date); return R
F={'none':None,
   'global>=7of10':lambda ix:(cnt.reindex(ix,method='ffill')>=7).values.astype(float),
   'global>=5of10':lambda ix:(cnt.reindex(ix,method='ffill')>=5).values.astype(float),
   'global<=9of10 (not all up)':lambda ix:(cnt.reindex(ix,method='ffill')<=9).values.astype(float),
   'vix<25 (prior day)':lambda ix:(vix.shift(1).reindex(ix,method='ffill')<25).values.astype(float),
   'vix>=15 (prior day)':lambda ix:(vix.shift(1).reindex(ix,method='ffill')>=15).values.astype(float)}
for k,f in F.items():
    A=pd.concat([run(m,f) for m in MK]).sort_values('date'); s=[W.stats(A,a,b) for a,b in W.ERAS]
    print(f'{k:28s}',' | '.join(f'n{x[0]} w{x[1]} {x[2]:+.0f}/yr dd{x[3]:.0f}' for x in s),flush=True)

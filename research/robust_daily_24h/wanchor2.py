import numpy as np, pandas as pd, wminute as M, wsearch as W
CFG={'GRXEUR':('Europe/Berlin',540,'^GDAXI'),'UKXGBP':('Europe/London',480,'^FTSE'),'JPXJPY':('Asia/Tokyo',540,'^N225'),'FRXEUR':('Europe/Paris',540,'^FCHI'),'AUXAUD':('Australia/Sydney',600,'^AXJO'),'HKXHKD':('Asia/Hong_Kong',570,'^HSI')}
for p,(tz,om,ysym) in CFG.items():
    z=M.load(p); t=pd.to_datetime(z['t'],unit='m'); lt=t.tz_localize('UTC').tz_convert(tz).tz_localize(None)
    r=pd.Series(np.abs(np.diff(np.log(z['c']),prepend=np.nan)),index=lt); mm=r.index.hour*60+r.index.minute
    res={}
    for lab,months in {'Jan':[1],'Jul':[7],'late Mar':[3],'early Nov':[11]}.items():
        good=tot=0
        for y in range(2012,2027):
            for mo in months:
                s=pd.Timestamp(f'{y}-{mo:02d}-{"25" if lab=="late Mar" else "02" if lab=="early Nov" else "12"}')
                q=r[s:s+pd.Timedelta(days=6)]; qm=q.index.hour*60+q.index.minute
                if len(q)<500: continue
                a=q[(qm>=om)&(qm<om+3)].mean(); b=q[(qm>=om-10)&(qm<om-1)].mean(); c=q[(qm>=om+60)&(qm<om+70)].mean()
                tot+=1; good+=(a>1.5*max(b if b==b else 0,c))
        res[lab]=f'{good}/{tot}'
    dc=pd.Series(z['dC'],index=pd.to_datetime(z['dates'],unit='D')); yc=W.d[ysym].close
    j=pd.concat([dc.pct_change()]+[yc.pct_change().shift(L) for L in (-1,0,1)],axis=1,sort=True).dropna()
    print(p,'local open spike seen:',res,'| daily corr vs Yahoo cash close lag -1/0/+1:',[round(j.iloc[:,0].corr(j.iloc[:,k]),2) for k in (1,2,3)],flush=True)

import pandas as pd, numpy as np
W={'winter Jan 2015':('2015-01-12','2015-01-31'),'summer Jul 2015':('2015-07-06','2015-07-25'),'mismatch Mar 2018 (old rule)':('2018-03-12','2018-03-23'),'winter Jan 2023':('2023-01-09','2023-01-28'),'summer Jul 2023':('2023-07-10','2023-07-29'),
   'mismatch Mar 2021':('2021-03-15','2021-03-26'),'mismatch Mar 2022':('2022-03-14','2022-03-25'),'mismatch Mar 2024':('2024-03-11','2024-03-29'),'mismatch Mar 2025':('2025-03-10','2025-03-28'),'mismatch Nov 2022':('2022-10-31','2022-11-04'),'mismatch Nov 2024':('2024-10-28','2024-11-01'),'summer Jul 2026':('2026-07-06','2026-07-24'),'winter Jan 2026':('2026-01-12','2026-01-30')}
allok=True
for p in ('SPXUSD','NSXUSD'):
    M=pd.read_parquet(f'/home/user/st/data/m_{p}.parquet')
    for lab,(a,b) in W.items():
        m=M[a:b]; r=np.log(m.c).diff().abs(); r=r[(r.index.hour>=12)&(r.index.hour<17)]
        g=r.groupby(r.index.hour*60+r.index.minute).median().reindex(range(720,1020)).fillna(0).values
        e=pd.Timestamp(a+' 09:30').tz_localize('America/New_York').tz_convert('UTC'); ek=e.hour*60+e.minute-720
        # compare: median abs 1-min move in the 30 min after expected open vs the 30 min before it; and same test 60 min earlier/later
        def ratio(k): return g[k:k+30].mean()/max(g[k-30:k].mean(),1e-12)
        rE=ratio(ek); rEarly=ratio(ek-60) if ek-60>=30 else np.nan; rLate=ratio(ek+60) if ek+90<=300 else np.nan
        ok=rE>1.5 and rE>np.nan_to_num(rEarly) and rE>np.nan_to_num(rLate); allok&=ok
        print(f'{p} {lab:28s} expected open {(ek+720)//60:02d}:{(ek+720)%60:02d} UTC: vol after/before x{rE:.2f} | same test 1h earlier x{rEarly:.2f} | 1h later x{rLate:.2f}  {"OK" if ok else "FAIL"}')
print('ALL 9:30 OPEN ANCHORS PASS' if allok else 'OPEN ANCHOR FAIL')

import pandas as pd, numpy as np, sys
sys.path.insert(0,'/home/user/nbcode'); from yload import yd
ok=True
for p,y in (('SPXUSD','^GSPC'),('NSXUSD','^NDX')):
    M=pd.read_parquet(f'/home/user/st/data/m_{p}.parquet')
    ny=M.index.tz_localize('UTC').tz_convert('America/New_York').tz_localize(None)
    M=M.set_axis(ny)
    Y=yd(y)
    for sh in (-60,0,60):
        # close at 16:00 NY = close of 15:59 bar, shifted by sh minutes
        t=M.index; mod=t.hour*60+t.minute
        c=M.c[mod==(15*60+59+sh)]; c.index=c.index.normalize()
        j=pd.concat([c,Y.close],axis=1,keys=['h','y']).dropna(); j=j[(j.index<'2023-02-01')|(j.index>'2023-07-31')]
        r=np.log(j).diff().dropna(); corr=r.h.corr(r.y); md=((j.h/j.y-1).abs()).median()*100
        for lab,(a,b) in {'winter':(1,2),'summer':(7,8)}.items():
            jj=r[r.index.month.isin([a,b])]
            print(f'{p} shift {sh:+d}m {lab}: ret corr {jj.h.corr(jj.y):.4f} n={len(jj)}')
        print(f'{p} shift {sh:+d}m ALL: ret corr {corr:.4f}, median |price diff| {md:.3f}%  days {len(j)}')
        if sh==0: ok&= corr>0.98
    # per-year corr at shift 0
    c=M.c[(M.index.hour*60+M.index.minute)==959]; c.index=c.index.normalize()
    j=pd.concat([c,Y.close],axis=1,keys=['h','y']).dropna(); r=np.log(j).diff().dropna()
    print(p,'per-year corr:',' '.join(f'{yr}:{g.h.corr(g.y):.3f}' for yr,g in r.groupby(r.index.year)))
# gold 17:00 NY break
X=pd.read_parquet('/home/user/st/data/m_XAUUSD.parquet'); X=X.set_axis(X.index.tz_localize('UTC').tz_convert('America/New_York').tz_localize(None))
for yr in (2015,2023,2025):
  for mo,lab in ((1,'winter'),(7,'summer'),(3,'Mar mismatch wk')):
    s=X[(X.index.year==yr)&(X.index.month==mo)&(X.index.weekday<4)]
    if mo==3: s=s[(s.index.day>=12)&(s.index.day<=22)]
    cnt=s.groupby(s.index.hour).size()
    print(f'XAU {yr} {lab}: bars in 17:00 NY hour={cnt.get(17,0)}, 16:00 hour={cnt.get(16,0)}, 18:00 hour={cnt.get(18,0)}')
print('CLOSE CHECK PASS' if ok else 'CLOSE CHECK FAIL')

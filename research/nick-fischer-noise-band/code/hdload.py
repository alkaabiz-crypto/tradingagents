import zipfile, glob, io, numpy as np, pandas as pd, os
HD='/home/user/st/data/data/hd/'; OUT='/home/user/st/data/m_%s.parquet'
def conv(ts, year):
    """histdata stamps: <=2018 New York wall clock (US DST); >=2019 Europe/Athens wall clock minus 7h (EU DST). -> UTC naive"""
    if year<=2018: return ts.dt.tz_localize('America/New_York',ambiguous='NaT',nonexistent='NaT').dt.tz_convert('UTC').dt.tz_localize(None)
    return (ts+pd.Timedelta(hours=7)).dt.tz_localize('Europe/Athens',ambiguous='NaT',nonexistent='NaT').dt.tz_convert('UTC').dt.tz_localize(None)
def build(p):
    parts=[]
    for f in sorted(glob.glob(HD+p+'_*.zip')):
        z=zipfile.ZipFile(f); n=[x for x in z.namelist() if x.endswith('.csv')][0]
        d=pd.read_csv(z.open(n),sep=';',header=None,names=['t','o','h','l','c','v'])
        ts=pd.to_datetime(d.t,format='%Y%m%d %H%M%S'); y=int(os.path.basename(f).split('_')[1][:4])
        d['t']=conv(ts,y); parts.append(d.dropna(subset=['t'])[['t','o','h','l','c']])
    m=pd.concat(parts).drop_duplicates('t').sort_values('t').set_index('t'); m.to_parquet(OUT%p); print(p,len(m),m.index[0],m.index[-1])
if __name__=='__main__':
    import sys
    for p in sys.argv[1:]: build(p)

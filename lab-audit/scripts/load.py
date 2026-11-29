import pandas as pd, numpy as np, zipfile, glob, os
def load_hd(p):
    f=f'/home/user/aud/{p}.parquet'
    if os.path.exists(f): return pd.read_parquet(f)
    out=[]
    for fn in sorted(glob.glob(f'/home/user/aud/fx/{p}_*.zip')):
        try:
            z=zipfile.ZipFile(fn); n=[x for x in z.namelist() if x.endswith('.csv')][0]
            out.append(pd.read_csv(z.open(n),sep=';',header=None,usecols=[0,1,2,3,4]))
        except Exception as e: print('skip',fn,e)
    d=pd.concat(out); t=pd.to_datetime(d[0],format='%Y%m%d %H%M%S')
    # histdata = New York local time WITH DST
    t=t.dt.tz_localize('America/New_York',ambiguous='NaT',nonexistent='NaT').dt.tz_convert('UTC').dt.tz_localize(None)
    X=pd.DataFrame({'o':d[1].values,'h':d[2].values,'l':d[3].values,'c':d[4].values},index=t.values)
    X=X[X.index.notna()].sort_index(); X=X[~X.index.duplicated()]
    X.to_parquet(f); return X
def ny(X): return X.index.tz_localize('UTC').tz_convert('America/New_York')

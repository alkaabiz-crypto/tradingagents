"""histdata 1-min loader for tradingagents (Nov 30 2026 fix).
histdata stamps = New York wall time with DST up to 2018. From 2019 the files follow the EU (London) DST calendar:
stamp = UTC-5 in winter and UTC-4 when London is on summer time. So in the US/EU mismatch weeks (mid-March and
late Oct-early Nov, ~15-20 days a year) the old 'America/New_York' localisation put every bar 1 hour early.
Verified with the SPXUSD 9:30 NY open spike and the 16:00 close break, per year and per mismatch window."""
import pandas as pd, numpy as np, zipfile, glob
def stamps_to_utc(t, mode='new'):
    t = pd.DatetimeIndex(t)
    if mode == 'old':
        return t.tz_localize('America/New_York', ambiguous='NaT', nonexistent='shift_forward').tz_convert('UTC').tz_localize(None)
    old = t.tz_localize('America/New_York', ambiguous='NaT', nonexistent='shift_forward').tz_convert('UTC').tz_localize(None)
    u = t + pd.Timedelta(hours=5)  # EST guess
    lon = pd.DatetimeIndex(u).tz_localize('UTC').tz_convert('Europe/London')
    eu = (lon.tz_localize(None) - pd.DatetimeIndex(u)) > pd.Timedelta(0)  # London on summer time
    new = u - pd.to_timedelta(np.where(eu, 1, 0), unit='h')
    return pd.DatetimeIndex(np.where(t >= pd.Timestamp('2019-01-01'), new, old))
def load(p, mode='new', root='fx'):
    out = []
    for f in sorted(glob.glob(f'{root}/{p}_*.zip')):
        try:
            z = zipfile.ZipFile(f); n = [x for x in z.namelist() if x.endswith('.csv')][0]
            out.append(pd.read_csv(z.open(n), sep=';', header=None, usecols=[0, 1, 2, 3, 4]))
        except Exception as ex: print('skip', f, ex)
    d = pd.concat(out); t = stamps_to_utc(pd.to_datetime(d[0], format='%Y%m%d %H%M%S'), mode)
    keep = ~pd.isna(t)
    X = pd.DataFrame({'o': d[1].values[keep], 'h': d[2].values[keep], 'l': d[3].values[keep], 'c': d[4].values[keep]}, index=t[keep]).sort_index()
    return X[~X.index.duplicated()]

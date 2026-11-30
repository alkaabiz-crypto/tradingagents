import sys, pandas as pd, numpy as np; from hdload import load
p, mode = sys.argv[1], sys.argv[2]; X = load(p, mode); X['r'] = (X.h - X.l) / X.c
ny = X.index.tz_localize('UTC').tz_convert('America/New_York'); X['hm'] = ny.hour * 60 + ny.minute; X['yr'] = ny.year
us = np.array([False]*len(X))
lon = X.index.tz_localize('UTC').tz_convert('Europe/London')
usd = (ny.tz_localize(None) - X.index) > pd.Timedelta(hours=-5); eud = (lon.tz_localize(None) - X.index) > pd.Timedelta(0)
X['cls'] = np.where(usd != eud, 'mismatch', np.where(usd, 'summer', 'winter'))
X = X[ny.dayofweek < 5]
def m(g, a, b): return g[(g.hm >= a) & (g.hm < b)].r.median()
bad = 0
for (y, c), g in X.groupby(['yr', 'cls']):
    o = m(g, 570, 575) / m(g, 540, 570); e = m(g, 510, 515) / m(g, 480, 510)
    ok = o > 1.5 and o > e
    bad += not ok
    if c == 'mismatch' or not ok: print(y, c, 'open spike at NY 9:30 %.1f vs 8:30 %.1f' % (o, e), 'OK' if ok else 'BAD')
print('BAD groups:', bad)

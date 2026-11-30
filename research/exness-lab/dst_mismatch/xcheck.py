import json, urllib.request, pandas as pd, numpy as np, sys; from hdload import load
hp, ys = sys.argv[1], sys.argv[2]
u = f"https://query1.finance.yahoo.com/v8/finance/chart/{ys}?interval=5m&range=60d"
r = json.load(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=60))["chart"]["result"][0]
Y = pd.Series(r["indicators"]["quote"][0]["close"], index=pd.to_datetime(r["timestamp"], unit="s")).dropna()
for mode in ('old', 'new'):
    X = load(hp, mode).c; X = X[X.index >= Y.index[0]].resample('5min', label='left').last().dropna()
    for name, a, b in (('mismatch Oct26-30', '2026-10-26', '2026-10-31'), ('normal Nov 2-27', '2026-11-02', '2026-11-28')):
        x = X[a:b].pct_change(); y = Y[a:b].pct_change()
        res = {lag: x.shift(lag // 5).corr(y) for lag in (-60, 0, 60)}
        best = max(res, key=res.get)
        print(mode, name, {k: round(v, 2) for k, v in res.items()}, 'best lag', best, 'min')

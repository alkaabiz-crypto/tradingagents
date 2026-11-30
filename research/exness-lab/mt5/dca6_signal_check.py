# Signal-level mirror of DCA6_EA.mq5 Dip2Count / VixReversal vs dca_paper.signal (the backtest/paper rules), corrected histdata daily bars.
import sys, os, json, numpy as np, pandas as pd
os.chdir('/home/user/hd/new'); sys.path.insert(0, '.')
import lib
import importlib.util
sp = importlib.util.spec_from_file_location('dpp', '/mnt/project-files/tradingagents-lab/dca_paper/dca_paper.py'); dp = importlib.util.module_from_spec(sp); sp.loader.exec_module(dp)
exec(open('/home/user/hd/ev.py').read().split("dp.yahoo = yahoo")[0].split("_cache = {}")[1].join(["_cache = {}",""]) if False else "")
import urllib.request, time
u = f"https://query1.finance.yahoo.com/v8/finance/chart/%5EVIX?interval=1d&period1=1262304000&period2={int(time.time())}"
r = json.load(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=60))["chart"]["result"][0]
V = pd.DataFrame({'c': r["indicators"]["quote"][0]["close"]}, index=pd.to_datetime(r["timestamp"], unit="s")).dropna()
dp.yahoo = lambda s, i, g: V
def ea_rsi(c, n):
    a = 1 / n; up = dn = 0; out = []
    for k in range(len(c)):
        if k == 0: out.append(np.nan); continue
        d = c[k] - c[k-1]; uu, ww = max(d, 0), max(-d, 0)
        if k == 1: up, dn = uu, ww
        else: up, dn = a * uu + (1 - a) * up, a * ww + (1 - a) * dn
        out.append(100.0 if dn == 0 else 100 - 100 / (1 + up / dn))
    return np.array(out)
for P, name in (('SPXUSD', 'dip2'), ('NSXUSD', 'vix_rev')):
    lib.init(P); M = lib.M
    D = pd.DataFrame({'Open': M['dO'], 'High': M['dH'], 'Low': M['dL'], 'Close': M['dC']}, index=pd.to_datetime(M['dates'], unit='D'))
    c, h, l = D.Close.values, D.High.values, D.Low.values; s200 = D.Close.rolling(200).mean().values; up = c > s200; dn = c < s200
    ref = dp.signal(name, D, up, dn, {}); ea = np.zeros(len(D), int)
    if name == 'dip2':
        r2 = ea_rsi(c, 2)
        for i in range(200, len(D)):
            if not up[i]: continue
            n = 0; hh, ll = max(h[i], h[i-1]), min(l[i], l[i-1])
            if hh > ll and (hh - c[i]) / (hh - ll) * -100 < -80: n += 1
            ibs = (c[i] - l[i]) / (h[i] - l[i]) if h[i] > l[i] else 0.5
            n += int(ibs < 0.2) + int(ibs < 0.1); n += c[i] <= l[i-5:i].min(); n += (c[i] < c[i-1] < c[i-2] < c[i-3])
            n += (D.index[i].dayofweek == 0 and c[i] < c[i-1]); n += r2[i] < 10; n += (r2[i] < r2[i-1] < r2[i-2] and r2[i-2] < 60 and r2[i] < 10)
            ea[i] = 1 if n >= 2 else 0
    else:
        v = V.c.copy(); v.index = pd.DatetimeIndex(v.index).tz_localize('UTC').tz_convert('America/New_York').tz_localize(None).normalize(); v = v[~v.index.duplicated(keep='last')]
        vd, vc = v.index.values, v.values
        for i in range(200, len(D)):
            k = np.searchsorted(vd, D.index.values[i], side='left') - 1
            if k < 10 or not up[i]: continue
            ea[i] = 1 if (vc[k-1] / vc[k-10:k].mean() > 1.15 and vc[k] / vc[k-1] - 1 < -0.05) else 0
    m = slice(200, None)
    print(P, name, 'days', len(D) - 200, 'signals backtest', int((ref[m] != 0).sum()), 'EA', int(ea[m].sum()), 'agree', int((np.clip(ref[m], 0, 1) == ea[m]).sum()))

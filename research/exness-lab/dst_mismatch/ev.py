import sys, os, json, numpy as np, pandas as pd
mode, codes = sys.argv[1], sys.argv[2].split(',')
os.chdir(f'/home/user/hd/{mode}'); sys.path.insert(0, '.'); sys.path.insert(1, '/mnt/project-files/tradingagents-lab/dca_paper')
import lib, lib2; from eng3 import run3
import importlib.util
spec = importlib.util.spec_from_file_location('dpp', '/mnt/project-files/tradingagents-lab/dca_paper/dca_paper.py'); dp = importlib.util.module_from_spec(spec); spec.loader.exec_module(dp)
_cache = {}
def yahoo(sym, iv, rng):
    if sym not in _cache:
        import urllib.request, time
        u = f"https://query1.finance.yahoo.com/v8/finance/chart/{sym}?interval=1d&period1=1262304000&period2={int(time.time())}"
        r = json.load(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=60))["chart"]["result"][0]; q = r["indicators"]["quote"][0]
        _cache[sym] = pd.DataFrame({k[0]: q[k] for k in ("open", "high", "low", "close")}, index=pd.to_datetime(r["timestamp"], unit="s")).dropna()
    return _cache[sym]
dp.yahoo = yahoo
MK = {'ES=F': 'SPXUSD', 'NQ=F': 'NSXUSD', 'GC=F': 'XAUUSD'}
MH = {'5day': 7200, 'eod': 390, 'nextopen': 1000, '2day': 2000}
for n, b in dp.BOTS.items():
    if b['code'] not in codes: continue
    p = MK.get(b['fut'], b['fut'].replace('=X', '')); lib2.init(p); M = lib.M
    D = pd.DataFrame({'Open': M['dO'], 'High': M['dH'], 'Low': M['dL'], 'Close': M['dC']}, index=pd.to_datetime(M['dates'], unit='D'))
    s200 = D.Close.rolling(200).mean(); up = (D.Close > s200).values; dn = (D.Close < s200).values
    sig = dp.signal(b['sig'], D, up, dn, b).astype(float)
    if b.get('filt') == 'calm': sig = lib2.dsig('x', 'calm', sig)
    if b.get('filt') == 'vixlo':
        v = yahoo('^VIX', '1d', '').c; v.index = pd.DatetimeIndex(v.index).tz_localize('UTC').tz_convert('America/New_York').tz_localize(None).normalize()
        v = v[~v.index.duplicated(keep='last')]; pc = v.rolling(252).rank(pct=True); pos = np.searchsorted(v.index.values, D.index.values, side='left') - 1
        sig = np.where((pos >= 0) & (pc.values[np.clip(pos, 0, None)] < 0.7), sig, 0.0)
    if b['dirm'] == 'long': sig = np.where(sig > 0, sig, 0.0)
    valid, dic = M['valid'], M['dic']
    s = np.where(valid, sig[dic], 0.0)
    allow = valid & ((M['since'] < 5) if b.get('win', 'once') == 'once' else True)
    z = np.zeros(len(s), np.bool_)
    if b['exit'] == 'sigoff': eL = M['dec0'] & M['exL_d'][dic]; eS = M['dec0'] & M['exS_d'][dic]
    elif b['exit'] == 'nextdec': eL = M['dec0']; eS = M['dec0']
    else: eL = eS = z
    L = np.zeros(12); L[:len(b['lots'])] = b['lots']
    eqp = np.full(len(s), np.nan); rec = np.zeros((20000, 4))
    r = run3(M['o'], M['h'], M['l'], M['c'], s, np.asarray(allow, np.bool_), M['trend'], eL, eS, M['atr'], lib.idx('2012-03-01'), len(s), b['step'], b['stepm'], L, b['ne'], b['tp'], b['stop'], MH.get(b['exit'], 0),
             b['cs'], b['spread'], b['slip'], 3000.0, rec, M['scl'], b.get('addm', 1), 0.0, 0.0, b['tptr'], z, z, eqp)
    rec = rec[:r[6]]; idx = pd.to_datetime(M['t'], unit='m')
    rl = np.zeros(len(s))
    for x in rec: rl[int(x[1]):] += x[2]
    e = pd.Series(np.where(np.isnan(eqp), rl, eqp), index=idx).resample('15min').min().ffill()
    bs = pd.DataFrame({'closed': idx[rec[:, 1].astype(int)], 'pnl': rec[:, 2]})
    out = {'code': b['code'], 'mode': mode, 'drop_all': round(float((e - e.cummax()).min())), 'won%': round(float((bs.pnl > 0).mean() * 100), 1)}
    for nm, a, zz in (('12-18', '2012', '2018-12-31'), ('19-23', '2019', '2023-12-31'), ('24+', '2024', '2027')):
        s_ = bs[(bs.closed >= a) & (bs.closed <= zz)]; ee = e[a:zz]
        out[nm] = [round(s_.pnl.sum()), len(s_), round(float((ee - ee.cummax()).min()))]
    yy = bs.groupby(bs.closed.dt.year).pnl.sum(); out['neg_years'] = [int(k) for k, v in yy.items() if v < 0]
    print(json.dumps(out), flush=True); e.to_pickle(f'/home/user/hd/eq_{mode}_{b["code"]}.pkl')

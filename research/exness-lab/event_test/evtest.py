# 'Sell before big news' test, tradingagents. Corrected histdata (hdload new) + Binance 15-min BTC.
import sys, os, numpy as np, pandas as pd, json
sys.path.insert(0, '/home/user/hd'); import events, hdload
COST = {'SPXUSD': (0.40, 0.10, 1.0, 0.14), 'NSXUSD': (1.12, 0.30, 1.0, 0.05), 'XAUUSD': (0.20, 0.05, 100.0, 0.01), 'EURUSD': (0.00012, 0.00002, 100000.0, 0.01),
        'GBPUSD': (0.00015, 0.00002, 100000.0, 0.01), 'USDJPY': (0.014, 0.002, None, 0.01), 'BCOUSD': (0.04, 0.01, 1000.0, 0.01), 'BTC': (6.40, 2.0, 1.0, 0.01)}
def minutes(p):
    if p == 'BTC':
        d = pd.read_pickle('btc15.pkl'); return d.t.values // 60000, d.o.values, d.c.values
    f = f'new/m_{p}.npz'
    if os.path.exists(f): M = np.load(f); return M['t'], M['o'], M['c']
    X = hdload.load(p, 'new', 'fx'); return X.index.values.astype('datetime64[m]').astype(np.int64), X.o.values, X.c.values
EV = None
def ev_lists():
    M = dict(np.load('new/m_EURUSD.npz'))
    return {'FOMC': events.fomc(), 'NFP': events.spike_days(M, 1, 10, [4]), 'CPI': events.spike_days(M, 9, 17, [0, 1, 2, 3, 4]), 'JacksonHole': events.jackson()}
ENT = {'1h': -60, '2h': -120, '4h': -240, '1d': -1440, '2d': -2880, '3d': -4320}
EXT = {'5m before': -5, '15m after': 15, '1h after': 60, 'next day': 1440}
def px(t, o, x, tol):
    i = np.searchsorted(t, x)
    ok = (i < len(t)); ii = np.clip(i, 0, len(t) - 1); ok &= (t[ii] - x) <= tol
    return np.where(ok, o[ii], np.nan)
def run(p, EVS, rng):
    t, o, c = minutes(p); sp, sl, cs, lot = COST[p]; last = c[-1]; tol = 30 if p != 'BTC' else 15
    res = []
    for ev, times in EVS.items():
        T = np.array([np.datetime64(x, 'm').astype(np.int64) for x in times]); T = T[(T > t[0] + 5000) & (T < t[-1] - 2000)]
        if len(T) < 10: continue
        # placebo: same weekday + time, random non-event weeks (shift by +-7..70 days)
        for en, eo in ENT.items():
            for xn, xo in EXT.items():
                if xo <= eo: continue
                pe, pxx = px(t, o, T + eo, tol), px(t, o, T + xo, tol); k = ~np.isnan(pe) & ~np.isnan(pxx)
                if k.sum() < 10: continue
                csv = cs if cs else 100000.0 / pe[k]
                scale = last / pe[k]
                for side in (-1, 1):
                    g = side * (pxx[k] - pe[k]); pnl = (g - sp - 2 * sl) * csv * lot * scale; pnl2 = (g - 2 * sp - 4 * sl) * csv * lot * scale
                    yrs = pd.to_datetime(T[k], unit='m').year
                    # placebo
                    pm = []
                    for j in range(300):
                        sh = rng.choice(np.r_[-70:-6:7, 7:71:7]) * 1440; TT = T[k] + sh
                        a, b = px(t, o, TT + eo, tol), px(t, o, TT + xo, tol); kk = ~np.isnan(a) & ~np.isnan(b)
                        if kk.sum() < 5: continue
                        cc = cs if cs else 100000.0 / a[kk]
                        pm.append(np.mean((side * (b[kk] - a[kk]) - sp - 2 * sl) * cc * lot * last / a[kk]))
                    pm = np.array(pm); eq = np.cumsum(pnl)
                    def per(m): s = pnl[m]; return round(float(s.sum()), 0)
                    res.append(dict(mkt=p, ev=ev, entry=en, exit=xn, side='SELL' if side < 0 else 'BUY', n=int(k.sum()), total=round(float(pnl.sum())),
                                    win=round(float((pnl > 0).mean() * 100)), t=round(float(pnl.mean() / pnl.std() * np.sqrt(len(pnl))), 2) if pnl.std() > 0 else 0,
                                    p_placebo=round(float((pm >= pnl.mean()).mean()), 3) if len(pm) else 1.0, x2=round(float(pnl2.sum())), drop=round(float((eq - np.maximum.accumulate(eq)).min())),
                                    y1219=per(yrs <= 2019), y2026=per(yrs >= 2020), pre24=per(yrs < 2024), post24=per(yrs >= 2024),
                                    per_yr=round(float(pnl.sum() / max(1, (T[k][-1] - T[k][0]) / 525600)), 0)))
    return res
if __name__ == '__main__':
    rng = np.random.default_rng(7); EVS = ev_lists(); out = []
    for p in sys.argv[1].split(','):
        r = run(p, EVS, rng); out += r; print(p, len(r), flush=True)
    pd.DataFrame(out).to_csv(f'evres_{sys.argv[2]}.csv', index=False)

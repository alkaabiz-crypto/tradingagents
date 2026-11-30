# Daily DCA research library: market arrays, the signals used by the paper rules (copied from /home/user/dca prep.py,
# brainlab.wr_sig, portall.init, lib2 calm filter), and a run wrapper with Exness-style costs and today's-price sizing.
import numpy as np, pandas as pd
from deng import runD
M = {}

def rsi(c, n):
    d = c.diff(); up = d.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean(); dn = (-d.clip(upper=0)).ewm(alpha=1 / n, adjust=False).mean()
    return 100 - 100 / (1 + up / dn)

def signals(D):
    o, h, l, c = D.Open, D.High, D.Low, D.Close
    S = {}; s200 = c.rolling(200).mean(); up = c > s200; dn = c < s200
    ibs = (c - l) / (h - l).replace(0, np.nan)
    S['ibs'] = np.where((ibs < 0.2) & up, 1, np.where((ibs > 0.8) & dn, -1, 0))
    S['ibs10'] = np.where((ibs < 0.1) & up, 1, np.where((ibs > 0.9) & dn, -1, 0))
    r2 = rsi(c, 2)
    S['rsi2'] = np.where((r2 < 10) & up, 1, np.where((r2 > 90) & dn, -1, 0))
    r3 = (r2 < r2.shift()) & (r2.shift() < r2.shift(2)) & (r2.shift(2) < 60) & (r2 < 10)
    r3s = (r2 > r2.shift()) & (r2.shift() > r2.shift(2)) & (r2.shift(2) > 40) & (r2 > 90)
    S['connorsR3'] = np.where(r3 & up, 1, np.where(r3s & dn, -1, 0))
    dnd = (c < c.shift()); upd = (c > c.shift())
    S['down3'] = np.where(dnd & dnd.shift(fill_value=False) & dnd.shift(2, fill_value=False) & up, 1, np.where(upd & upd.shift(fill_value=False) & upd.shift(2, fill_value=False) & dn, -1, 0))
    S['low5'] = np.where((c <= l.rolling(5).min().shift()) & up, 1, np.where((c >= h.rolling(5).max().shift()) & dn, -1, 0))
    dow = D.index.dayofweek
    S['turn_tue'] = np.where((dow == 0) & (c < c.shift()).values & up.values, 1, 0)
    return {k: np.nan_to_num(np.asarray(v, dtype=np.float64)) for k, v in S.items()}

def wr_sig(n, thr, h, l, c):
    s200 = c.rolling(200).mean(); up = (c > s200).values; dn = (c < s200).values
    wr = ((h.rolling(n).max() - c) / (h.rolling(n).max() - l.rolling(n).min()).replace(0, np.nan) * -100).values
    return np.nan_to_num(np.where((wr < -thr) & up, 1., np.where((wr > -(100 - thr)) & dn, -1., 0.)))

def setup(D, sigD=None, spread_pct=None, spread_abs=None, slip_pct=None, slip_abs=None, L0=1.0, whole=True, bars=None):
    """D: daily OHLC (signal bars). bars: optional (O,H,L,C) arrays used for trading (default = D)."""
    M.clear(); c = D.Close
    tr14 = pd.concat([D.High - D.Low, (D.High - c.shift()).abs(), (D.Low - c.shift()).abs()], axis=1).max(axis=1).rolling(14).mean()
    M['dates'] = D.index.values.astype('datetime64[D]')
    O, H, L, C = (D.Open.values, D.High.values, D.Low.values, D.Close.values) if bars is None else bars
    M.update(O=np.ascontiguousarray(O, float), H=np.ascontiguousarray(H, float), L=np.ascontiguousarray(L, float), C=np.ascontiguousarray(C, float))
    M['atr'] = np.nan_to_num(tr14.values)
    tr = np.sign(c - c.rolling(200).mean()).fillna(0).values
    M['addok'] = np.r_[0.0, tr[:-1]]  # trend known at the start of day i = prior close
    M['exL'] = np.r_[False, (c.values[1:] > D.High.values[:-1])]; M['exS'] = np.r_[False, (c.values[1:] < D.Low.values[:-1])]
    M['scl'] = M['C'][-1] / M['C']
    M['spr'] = np.full(len(D), spread_abs) if spread_abs is not None else spread_pct * M['C']
    M['slp'] = np.full(len(D), slip_abs) if slip_abs is not None else slip_pct * M['C']
    M['L0'] = L0; M['whole'] = whole
    atrp = pd.Series(M['atr'] / c.values).rolling(252, min_periods=60).rank(pct=True).values
    M['calm'] = atrp < 0.7
    S = signals(D) if sigD is None else sigD
    S[('wr', 2, 80)] = wr_sig(2, 80, D.High, D.Low, c); S[('wr', 5, 90)] = wr_sig(5, 90, D.High, D.Low, c)
    cnt = np.clip(S[('wr', 2, 80)], 0, 1) + sum(np.clip(S[k], 0, 1) for k in ['ibs', 'ibs10', 'low5', 'down3', 'turn_tue', 'rsi2', 'connorsR3'])
    S['dip2'] = (cnt >= 2).astype(float); S['dip3'] = (cnt >= 3).astype(float)
    M['S'] = S

def lots(n, am):
    L = np.zeros(12); L0 = M['L0']
    for j in range(n + 1):
        L[j] = max(L0, round(L0 * am ** j)) if M['whole'] else max(L0, np.round(L0 * am ** j / 0.01) * 0.01)
    return L

def idx(a): return int(np.searchsorted(M['dates'], np.datetime64(a, 'D')))

MH = {'5day': 5, 'eod': 1, 'nextopen': 1, '2day': 2, 'nextdec': 1}
TPMODE = [0]
def R(sig, c, filt, a, b, base=None, cap=3000.0, cm=1.0, nrec=0):
    """c = (dirm, win, step, stepm, ne, am, tp, stop, exit, addm) as in portall.RULES. win is ignored (daily: open at the close only)."""
    dirm, win, step, stepm, ne, am, tp, stop, ex, addm = c
    d = (M['S'][sig] if base is None else base).copy()
    if filt == 'calm': d = np.where(M['calm'], d, 0.0)
    if dirm == 'long': d[d < 0] = 0
    if dirm == 'short': d[d > 0] = 0
    z = np.zeros(len(d), np.bool_)
    eL = M['exL'] if ex == 'sigoff' else z; eS = M['exS'] if ex == 'sigoff' else z
    rec = np.zeros((max(nrec, 1), 4))
    r = runD(M['O'], M['H'], M['L'], M['C'], d, M['addok'], eL, eS, M['atr'], idx(a), idx(b), step, stepm, lots(ne, am), ne, tp, stop,
             MH.get(ex, 0), 1.0, M['spr'] * cm, M['slp'] * cm, cap, M['scl'], addm, rec, TPMODE[0])
    return (r, rec[:r[6]]) if nrec else r

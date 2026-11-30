# Independent Python mirror of DCA5_EA.mq5 (daily bars, signals, calm, decision timing, day-window reopen, adds, TP/stop/exits)
# run on histdata M1, compared basket-by-basket with the research engine (lib2.one) for 2024-01-01 .. 2026-11-13.
import numpy as np, pandas as pd, sys
sys.path.insert(0, '/home/user/dca'); import lib, lib2, brainlab as B
BOTS = {  # code: (P, sig, n/thr, both, dayWin, calm, step, stepm, ne, lots, tp, stop, exit, addm)
 'A': ('SPXUSD', 'wr', (2, 80), True, False, True, .15, 1.0, 2, [.14, .21, .32], .5, 3.0, 'sigoff', False),
 'U': ('NSXUSD', 'wr', (5, 90), False, True, True, .6, 1.0, 1, [.05, .10], .3, 1.5, 'none', True),
 'I': ('SPXUSD', 'ibs', .2, False, False, False, .25, 1.5, 2, [.14, .14, .14], .5, 0.0, 'sigoff', False),
 'T': ('SPXUSD', 'ibs', .1, False, True, False, .4, 1.0, 1, [.14, .28], .5, 3.0, '5day', True),
 'W': ('SPXUSD', 'tue', None, False, True, False, .6, 1.0, 1, [.14, .28], .5, 3.0, '5day', True)}
ENG = {'A': ('wr2', 'both', 'once', .15, 1.0, 2, 1.5, .5, 3.0, 'sigoff', 0), 'U': ('wr2', 'long', 'day', .6, 1.0, 1, 2.0, .3, 1.5, 'none', 1),
       'I': ('ibs', 'long', 'once', .25, 1.5, 2, 1.0, .5, 0.0, 'sigoff', 0), 'T': ('ibs10', 'long', 'day', .4, 1.0, 1, 2.0, .5, 3.0, '5day', 1),
       'W': ('turn_tue', 'long', 'day', .6, 1.0, 1, 2.0, .5, 3.0, '5day', 1)}
FILT = {'A': 'calm', 'U': 'calm', 'I': 'none', 'T': 'none', 'W': 'none'}
A0, A1 = '2024-01-01', '2026-11-14'
def mirror(code):
    P, sig, par, both, dayw, calm, step, stepm, ne, lots, tp, stop, ex, addm = BOTS[code]
    lib.init(P); M = lib.M; sp, sl, cs, L0 = lib.COST[P]
    t = pd.to_datetime(M['t'], unit='m'); ny = t.tz_localize('UTC').tz_convert('America/New_York').tz_localize(None)
    mm = (ny.hour * 60 + ny.minute).values; dow = ny.dayofweek.values; day = ny.normalize()
    ses = (mm >= 570) & (mm <= 955) & (dow < 5)
    df = pd.DataFrame({'d': day[ses], 'o': M['o'][ses], 'h': M['h'][ses], 'l': M['l'][ses], 'c': M['c'][ses]})
    g = df.groupby('d'); D = pd.DataFrame({'O': g.o.first(), 'H': g.h.max(), 'L': g.l.min(), 'C': g.c.last(), 'n': g.size()}); D = D[D.n >= 60]
    # last session bar index per day -> decision minute = next minute bar (15:56 or first bar after)
    lastidx = pd.Series(np.where(ses)[0], index=day[ses]).groupby(level=0).max().reindex(D.index)
    c, h, l = D.C, D.H, D.L; s200 = c.rolling(200).mean(); up = (c > s200).values; dn = (c < s200).values
    tr = pd.concat([h - l, (h - c.shift()).abs(), (l - c.shift()).abs()], axis=1).max(axis=1); atr = tr.rolling(14).mean()
    calmv = ((atr / c).rolling(252, min_periods=60).rank(pct=True) < 0.7).values
    if sig == 'wr':
        n, thr = par; hh = h.rolling(n).max(); ll = l.rolling(n).min(); wr = ((hh - c) / (hh - ll) * -100).values
        S = np.where((wr < -thr) & up, 1, np.where((wr > -(100 - thr)) & dn, -1, 0))
    elif sig == 'ibs':
        ibs = ((c - l) / (h - l)).values; S = np.where((ibs < par) & up, 1, 0)
    else:
        S = np.where((D.index.dayofweek == 0) & (c < c.shift()).values & up, 1, 0)
    if not both: S = np.where(S > 0, S, 0)
    if calm: S = np.where(calmv, S, 0)
    trend = np.where(up, 1, np.where(dn, -1, 0)); exL = (c > h.shift()).values; exS = (c < l.shift()).values
    dec = lastidx.values + 1  # decision bar index
    o, H, Lo, C = M['o'], M['h'], M['l'], M['c']; scl = M['scl']
    i0 = int(np.searchsorted(M['t'], np.datetime64(A0, 'm').astype(np.int64))); i1 = int(np.searchsorted(M['t'], np.datetime64(A1, 'm').astype(np.int64)))
    # histdata sometimes has no bars for minutes after 15:55; the live EA still trades at 15:56, the backtest skips 'once' entries then
    Tm = M['t']; gap = {int(x): (Tm[x] - Tm[x - 1]) > 5 for x in dec if i0 <= x < i1}
    decset = {int(x): k for k, x in enumerate(dec) if i0 <= x < i1}
    out = []; k = 0; px = []; lt = []; d = 0; sigt = 0; atrd = 0; tr_ = 0; stp = nxt = tpd = sld = 0; t0 = 0; s_scl = 1
    def close(i, f):
        nonlocal k, px, lt
        avg = np.dot(px, lt) / sum(lt); p = sum(lt) * cs * s_scl * ((f - sl) - avg) if d > 0 else sum(lt) * cs * s_scl * (avg - (f + sp + sl))
        out.append((t0, i, p, k)); k = 0; px = []; lt = []
    def start(i):
        nonlocal k, px, lt, d, stp, nxt, tpd, sld, t0, s_scl
        d = sigt; stp = step * atrd; tpd = tp * atrd; sld = stop * atrd; t0 = i; s_scl = scl[i]
        f = (o[i] + sp + sl) if d > 0 else (o[i] - sl); px = [f]; lt = [lots[0]]; k = 1; nxt = f - stp if d > 0 else f + stp
    for i in range(i0, i1):
        if i in decset:
            j = decset[i]
            if k > 0 and ex == 'sigoff' and ((d > 0 and exL[j]) or (d < 0 and exS[j])): close(i, o[i] if d > 0 else o[i])
            sigt = int(S[j]); atrd = atr.values[j]; tr_ = trend[j]
            if k == 0 and sigt != 0 and atrd > 0 and (dayw or not gap[i]): start(i); continue
        elif k == 0 and dayw and sigt != 0 and atrd > 0:
            start(i); continue
        if k == 0: continue
        if ex == '5day' and i - t0 >= 7200: close(i, o[i]); continue
        if d > 0:
            avg = np.dot(px, lt) / sum(lt); stl = avg - sld if sld > 0 else -1e18
            added = False
            while True:
                avg = np.dot(px, lt) / sum(lt); stl = avg - sld if sld > 0 else -1e18
                can = k <= ne and stp > 0 and (not addm or tr_ > 0); addl = nxt - sp if can else -1e18
                if stl >= addl and Lo[i] <= stl: close(i, min(stl, o[i])); break
                if addl > stl and Lo[i] <= addl:
                    f = min(addl, o[i]) + sp + sl; px.append(f); lt.append(lots[k]); k += 1; added = True; stp *= stepm; nxt = f - stp; continue
                break
            if k > 0 and not added:
                avg = np.dot(px, lt) / sum(lt)
                if H[i] >= avg + tpd: close(i, max(avg + tpd, o[i]))
        else:
            # short side in exit coordinates u = -(bid + spread)
            added = False
            while True:
                avg = np.dot(px, lt) / sum(lt)  # bid fills - slip
                stl = avg + sld if sld > 0 else 1e18
                can = k <= ne and stp > 0 and (not addm or tr_ < 0); addl = nxt if can else 1e18
                if stl <= addl and H[i] + sp >= stl: close(i, max(stl, o[i] + sp) - sp); break
                if addl < stl and H[i] >= addl:
                    f = max(addl, o[i]) - sl; px.append(f); lt.append(lots[k]); k += 1; added = True; stp *= stepm; nxt = f + stp; continue
                break
            if k > 0 and not added:
                avg = np.dot(px, lt) / sum(lt)
                if Lo[i] + sp <= avg - tpd: close(i, min(avg - tpd, o[i] + sp) - sp)
    return pd.DataFrame(out, columns=['t0', 't1', 'pnl', 'orders'])
def engine(code):
    P = BOTS[code][0]; lib2.init(P); M = lib.M; sg = ENG[code][0]
    base = B.wr_sig(*BOTS[code][2], M) if BOTS[code][1] == 'wr' else lib.daily(sg).astype(float)
    if ENG[code][1] == 'long': base = np.where(base > 0, base, 0.)
    r, rec = lib2.one(ENG[code], A0, A1, (None, 0, 0, 0, 'none', FILT[code]), base=base, nrec=5000)
    return pd.DataFrame(rec, columns=['t0', 't1', 'pnl', 'orders']).astype({'t0': int, 't1': int, 'orders': int})
if __name__ == '__main__':
    for code in sys.argv[1:] or BOTS:
        m = mirror(code); e = engine(code)
        j = m.merge(e, on='t0', how='outer', suffixes=('_ea', '_bt'), indicator=True)
        both = j[j._merge == 'both']; same = (both.t1_ea == both.t1_bt) & (np.abs(both.pnl_ea - both.pnl_bt) < 0.02 * np.abs(both.pnl_bt).clip(lower=1))
        print(f"{code}: EA mirror {len(m)} baskets ${m.pnl.sum():.0f} | backtest {len(e)} baskets ${e.pnl.sum():.0f} | same open {len(both)} | same close+P&L {int(same.sum())} | only EA {int((j._merge=='left_only').sum())} only BT {int((j._merge=='right_only').sum())}", flush=True)
        bad = j[(j._merge != 'both') | ~(((j.t1_ea == j.t1_bt) & (np.abs(j.pnl_ea - j.pnl_bt) < 0.02 * np.abs(j.pnl_bt).clip(lower=1))))]
        if len(bad): bad.head(6).to_csv(sys.stdout, index=False)

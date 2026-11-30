"""Paper ledger for the tradingagents signal-led DCA bots (Nov 29 2026 research, research/dca-signal-bots/).
Replays Yahoo 1-min futures bars (NQ=F for USTEC, ES=F for US500) from START through the same engine as the backtest.
Exness Standard swap-free costs, min lots. Run once a day after the US close (e.g. 21:30 UTC weekdays).
Writes ledger.json next to this file."""
import json, os, sys, urllib.request, numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from eng2 import run2
# kill: each bot stops at -$300 of its own; core pair (USTEC IBS + US500 %R2 + Gold 3-down) also -$300 combined
START = os.environ.get('DCA_START', '2026-11-30'); KILL = -300.0
BOTS = {  # sess: 'cash' = 09:30-15:55 NY bar, signal at 15:56; 'fx1630' = 16:30-to-16:30 NY day, signal at 16:31
 # Nov 29 21:15 UTC: histdata DST bug fixed -> only US500 %R2 still passes. USTEC IBS, USTEC 5-day low, US500 IBS<0.1, Gold 3-down, USTEC RSI3 removed.
 # Nov 29 21:55 UTC: price-level fix (baskets sized at today's index level) -> US500 %R2 fails (2012-23 drop $603), removed.
 # corrected-data passers (audit passed, price-level scaled): IBS long drop $258, IBS<0.1 all-day drop $245; together $403 -> each has its own -$300 kill
 'US500 IBS long DCA': dict(fut='ES=F', cash='^GSPC', sess='cash', sig='ibs', dirm='long', step=0.25, stepm=1.5, ne=2, lots=[0.14, 0.14, 0.14], tp=0.5, stop=0.0, tptr=0.0, exit='sigoff', addm=0, spread=0.40, slip=0.10, cs=1.0),
 # Nov 29 22:40 UTC: full %R re-optimisation (3,000 settings, today's prices, audit passed): 5 of 16 pass all checks; best two added.
 'US500 %R2-80 calm DCA': dict(fut='ES=F', cash='^GSPC', sess='cash', sig='wr', n=2, thr=80, filt='calm', dirm='both', win='once', step=0.15, stepm=1.0, ne=2, lots=[0.14, 0.21, 0.32], tp=0.5, stop=3.0, tptr=0.0, exit='sigoff', addm=0, spread=0.40, slip=0.10, cs=1.0),
 'US500 %R2-80 calm 5-day DCA': dict(fut='ES=F', cash='^GSPC', sess='cash', sig='wr', n=2, thr=80, filt='calm', dirm='both', win='once', step=0.6, stepm=1.5, ne=1, lots=[0.14, 0.28], tp=0.5, stop=3.0, tptr=0.0, exit='5day', addm=0, spread=0.40, slip=0.10, cs=1.0),
 'USTEC %R5-90 calm DCA': dict(fut='NQ=F', cash='^NDX', sess='cash', sig='wr', n=5, thr=90, filt='calm', dirm='long', win='day', step=0.6, stepm=1.0, ne=1, lots=[0.05, 0.10], tp=0.3, stop=1.5, tptr=0.0, exit='none', addm=1, spread=1.12, slip=0.30, cs=1.0),
 'US500 5-day-low DCA': dict(fut='ES=F', cash='^GSPC', sess='cash', sig='low5', dirm='both', win='once', step=0.25, stepm=1.0, ne=1, lots=[0.14, 0.21], tp=0.3, stop=0.0, tptr=0.0, exit='5day', addm=1, spread=0.40, slip=0.10, cs=1.0),
 'Gold IBS long DCA (390-min cap)': dict(fut='GC=F', cash='GC=F', raw=True, sess='fx1630', sig='ibs', dirm='long', win='once', step=0.6, stepm=1.0, ne=1, lots=[0.01, 0.02], tp=0.2, stop=1.5, tptr=0.0, exit='eod', addm=1, spread=0.20, slip=0.05, cs=100.0),
 'US500 Turnaround Tuesday DCA': dict(fut='ES=F', cash='^GSPC', sess='cash', sig='turn_tue', dirm='long', win='day', step=0.6, stepm=1.0, ne=1, lots=[0.14, 0.28], tp=0.5, stop=3.0, tptr=0.0, exit='5day', addm=1, spread=0.40, slip=0.10, cs=1.0),
 'US500 2-signal dip DCA': dict(fut='ES=F', cash='^GSPC', sess='cash', sig='dip2', filt='calm', dirm='long', win='once', step=0.4, stepm=1.5, ne=1, lots=[0.14, 0.28], tp=0.5, stop=0.0, tptr=0.0, exit='sigoff', addm=1, spread=0.40, slip=0.10, cs=1.0),
 'US500 IBS<0.1 all-day DCA': dict(fut='ES=F', cash='^GSPC', sess='cash', sig='ibs10', dirm='long', win='day', step=0.4, stepm=1.0, ne=1, lots=[0.14, 0.28], tp=0.5, stop=3.0, tptr=0.0, exit='5day', spread=0.40, slip=0.10, cs=1.0),
}
def yahoo(sym, interval, rng):
    u = f"https://query1.finance.yahoo.com/v8/finance/chart/{sym}?interval={interval}&range={rng}"
    r = json.load(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=60))["chart"]["result"][0]
    q = r["indicators"]["quote"][0]
    return pd.DataFrame({k[0]: q[k] for k in ("open", "high", "low", "close")}, index=pd.to_datetime(r["timestamp"], unit="s")).dropna()
def minutes(sym):
    f = os.path.join(HERE, 'data', sym.replace('=', '_') + '_1m.csv')
    new = yahoo(sym, '1m', '7d')
    if os.path.exists(f):
        old = pd.read_csv(f, index_col=0, parse_dates=True); new = pd.concat([old, new]); new = new[~new.index.duplicated(keep='last')]
    new = new.sort_index(); new.to_csv(f); return new
def sessions(m1, m5, sess='cash'):
    X = pd.concat([m5[m5.index < m1.index[0]], m1]).sort_index()
    ny = X.index.tz_localize('UTC').tz_convert('America/New_York'); mm = ny.hour * 60 + ny.minute
    if sess == 'cash':
        k = (mm >= 570) & (mm <= 955); Y = X[k].copy(); Y['d'] = ny[k].tz_localize(None).normalize()
    else:  # day = (16:30 previous, 16:30]
        Y = X.copy(); Y['d'] = (ny.tz_localize(None).normalize() + pd.to_timedelta((mm > 990).astype(int), unit='D'))
    D = Y.groupby('d').agg(Open=('o', 'first'), High=('h', 'max'), Low=('l', 'min'), Close=('c', 'last'), last=('c', lambda s: s.index[-1]), n=('c', 'size'))
    D = D[(D.n >= 12) & (D.index.dayofweek < 5)].drop(columns='n')
    return D
def rsi(c, n):
    d = c.diff(); up = d.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean(); dn = (-d.clip(upper=0)).ewm(alpha=1 / n, adjust=False).mean()
    return 100 - 100 / (1 + up / dn)
def signal(name, D, up, dn, b=None):
    o, h, l, c = D.Open, D.High, D.Low, D.Close
    if name == 'wr':
        n, thr = b['n'], b['thr']
        wr = ((h.rolling(n).max() - c) / (h.rolling(n).max() - l.rolling(n).min()).replace(0, np.nan) * -100).values
        return np.where((wr < -thr) & up, 1, np.where((wr > -(100 - thr)) & dn, -1, 0))
    ibs = ((c - l) / (h - l).replace(0, np.nan)).values
    if name == 'ibs': return np.where((ibs < 0.2) & up, 1, np.where((ibs > 0.8) & dn, -1, 0))
    if name == 'dip2':  # at least 2 of 8 US500 dip signals agree (all long, above the 200-day average)
        parts = [signal(k, D, up, dn, dict(n=2, thr=80)) for k in ('wr', 'ibs', 'ibs10', 'low5', 'down3', 'turn_tue')]
        r2 = rsi(c, 2)
        parts.append(np.where((r2 < 10).values & up, 1, 0))
        r3 = ((r2 < r2.shift()) & (r2.shift() < r2.shift(2)) & (r2.shift(2) < 60) & (r2 < 10)).values
        parts.append(np.where(r3 & up, 1, 0))
        return np.where(sum(np.clip(p, 0, 1) for p in parts) >= 2, 1, 0)
    if name == 'turn_tue':  # Monday closes down, above the 200-day average -> buy (basket can open any time Tuesday)
        return np.where((D.index.dayofweek == 0) & (c < c.shift()).values & up, 1, 0)
    if name == 'ibs10': return np.where((ibs < 0.1) & up, 1, np.where((ibs > 0.9) & dn, -1, 0))
    if name == 'wr2':
        wr = ((h.rolling(2).max() - c) / (h.rolling(2).max() - l.rolling(2).min()).replace(0, np.nan) * -100).values
        return np.where((wr < -90) & up, 1, np.where((wr > -10) & dn, -1, 0))
    if name == 'low5': return np.where((c <= l.rolling(5).min().shift()).values & up, 1, np.where((c >= h.rolling(5).max().shift()).values & dn, -1, 0))
    if name == 'rsi3':
        r = rsi(c, 3).values; return np.where((r < 15) & up, 1, np.where((r > 85) & dn, -1, 0))
    if name == 'down3':
        a = (c < c.shift()); b = (c > c.shift())
        d3 = (a & a.shift(fill_value=False) & a.shift(2, fill_value=False)).values; u3 = (b & b.shift(fill_value=False) & b.shift(2, fill_value=False)).values
        return np.where(d3 & up, 1, np.where(u3 & dn, -1, 0))
    raise ValueError(name)
def to_cash(X, cash):
    # AUDIT FIX Nov 29 2026: Yahoo ES=F/NQ=F is a continuous futures series. At each quarterly roll (next: mid-Dec 2026)
    # it jumps by the basis (~0.5-1%, ~40-60 US500 pts), which would fake a take-profit, an add or a loss in the replay.
    # Scale every bar to the cash index with one ratio per futures session day (18:00 NY prev day -> 17:00 NY), set at that
    # day's 16:00 NY cash close, so the roll is absorbed at the session break. Today's unfinished session uses the last ratio.
    ny = X.index.tz_localize('UTC').tz_convert('America/New_York'); mm = ny.hour * 60 + ny.minute
    sd = ny.tz_localize(None).normalize() + pd.to_timedelta((mm >= 17 * 60).astype(int), unit='D')
    sd = pd.DatetimeIndex([d + pd.Timedelta(days=(7 - d.dayofweek) % 7 if d.dayofweek >= 5 else 0) for d in sd])
    k = mm < 16 * 60; fc = pd.Series(X.c.values[k], index=ny[k].tz_localize(None).normalize()).groupby(level=0).last()
    cc = cash.c.copy(); cc.index = pd.DatetimeIndex(cc.index).tz_localize('UTC').tz_convert('America/New_York').tz_localize(None).normalize()
    ratio = (cc / fc).dropna()
    r = pd.Series(ratio.reindex(sd).values, index=X.index).ffill().fillna(ratio.iloc[-1] if len(ratio) else 1.0)
    Y = X.copy()
    for k_ in ('o', 'h', 'l', 'c'): Y[k_] = X[k_].values * r.values
    return Y
def bot(name, b):
    cash = yahoo(b['cash'], '1d', '2y'); s200 = cash.c.rolling(200).mean()
    tc = (lambda X, C: X) if b.get('raw') else to_cash
    m1 = tc(minutes(b['fut']), cash); m5 = tc(yahoo(b['fut'], '5m', '60d'), cash); D = sessions(m1, m5, b['sess'])
    up = (cash.c > s200).reindex(D.index, method='ffill').fillna(False).values; dn = (cash.c < s200).reindex(D.index, method='ffill').fillna(False).values
    o, h, l, c = D.Open, D.High, D.Low, D.Close
    sig = signal(b['sig'], D, up, dn, b)
    if b.get('filt') == 'calm':  # ATR14/close below its 70th percentile of the last 252 cash days (same as backtest)
        ch, cl, cc = cash.h, cash.l, cash.c
        a14 = pd.concat([ch - cl, (ch - cc.shift()).abs(), (cl - cc.shift()).abs()], axis=1).max(axis=1).rolling(14).mean()
        cp = (a14 / cc).rolling(252, min_periods=60).rank(pct=True); cp.index = pd.DatetimeIndex(cp.index).normalize()
        calm = (cp.reindex(D.index, method='ffill') < 0.7).fillna(False).values; sig = np.where(calm, sig, 0)
    if b['dirm'] == 'long': sig = np.where(sig > 0, sig, 0)
    tr = pd.concat([h - l, (h - c.shift()).abs(), (l - c.shift()).abs()], axis=1).max(axis=1).rolling(14).mean().fillna(0).values
    exL = (c > h.shift()).values; exS = (c < l.shift()).values; trend = np.where(up, 1.0, np.where(dn, -1.0, 0.0))
    M = m1[m1.index >= pd.Timestamp(START)]
    if len(M) == 0: return {'bot': name, 'note': 'no bars yet'}
    t = M.index.values.astype('datetime64[m]').astype(np.int64); dt = (pd.DatetimeIndex(D['last']) + pd.Timedelta(minutes=1)).values.astype('datetime64[m]').astype(np.int64)
    di = np.searchsorted(dt, t, side='right') - 1; ok = di >= 0; dic = np.clip(di, 0, None); since = np.where(ok, t - dt[dic], 10**9)
    s = np.where(ok, sig[dic], 0).astype(float); allow = ok & (since < 5) if b.get('win', 'once') == 'once' else ok; dec0 = ok & (since == 0)
    z = np.zeros(len(t), np.bool_)
    eL, eS = (dec0 & exL[dic], dec0 & exS[dic]) if b['exit'] == 'sigoff' else (z, z)
    atr = np.where(ok, tr[dic], 0.0); ad = np.where(ok, trend[dic], 0.0)
    rec = np.zeros((5000, 4)); L = np.zeros(12); L[:len(b['lots'])] = b['lots']
    r = run2(M.o.values, M.h.values, M.l.values, M.c.values, s, allow, ad, eL, eS, atr, 0, len(t), b['step'], b['stepm'], L, b['ne'], b['tp'], b['stop'], 7200 if b['exit'] == '5day' else (390 if b['exit'] == 'eod' else 0),
             b['cs'], b['spread'], b['slip'], 3000.0, rec, b.get('addm', 1), 0.0, 0.0, b['tptr'], z, z)
    bs = [dict(opened=str(M.index[int(x[0])]), closed=str(M.index[int(x[1])]), orders=int(x[3]), pnl=round(float(x[2]), 2)) for x in rec[:r[6]]]
    realized = sum(x['pnl'] for x in bs)
    last = D.iloc[-1]; today = int(sig[-1])
    return {'bot': name, 'baskets': bs, 'realized': round(realized, 2), 'open_basket': bool(r[5]), 'total_incl_open': round(float(r[0]), 2),
            'wins': int(sum(x['pnl'] > 0 for x in bs)), 'max_drop': round(float(r[1]), 2),
            'last_session': str(D.index[-1].date()), 'last_signal': {1: 'BUY basket at close', -1: 'SELL basket at close', 0: 'none'}[today],
            'atr14': round(float(tr[-1]), 1), 'data_to': str(m1.index[-1]), 'killed': float(r[0]) <= KILL}
if __name__ == '__main__':
    out = {'start': START, 'kill_combined': KILL, 'bots': [bot(n, b) for n, b in BOTS.items()]}
    tot = sum(x.get('total_incl_open', 0) for x in out['bots']); out['combined'] = round(tot, 2)
    core = sum(x.get('total_incl_open', 0) for x in out['bots'] if x['bot'] in BOTS); out['core_combined'] = round(core, 2); out['core_killed'] = core <= KILL
    json.dump(out, open(os.path.join(HERE, 'ledger.json'), 'w'), indent=1); print(json.dumps(out, indent=1)[:3000])

"""Paper ledger for the tradingagents signal-led DCA bots (Nov 29 2026 research, research/dca-signal-bots/).
Replays Yahoo 1-min futures bars (NQ=F for USTEC, ES=F for US500) from START through the same engine as the backtest.
Exness Standard swap-free costs, min lots. Run once a day after the US close (e.g. 21:30 UTC weekdays).
Writes ledger.json next to this file."""
import json, os, sys, urllib.request, numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from eng2 import run2
# kill: each bot stops at -$300 of its own; core pair (USTEC IBS + US500 %R2 + Gold 3-down) also -$300 combined
START = os.environ.get('DCA_START', '2026-11-30'); KILL = -300.0
def FX(p, sp, cs=100000.0, slip=0.00002): return dict(fut=p + '=X', cash=p + '=X', raw=True, sess='fx1630', spread=sp, slip=slip, cs=cs, tptr=0.0)
STK = lambda t: dict(fut=t, cash=t, raw=True, sess='cash', spread=0.0, slip=0.0, spread_pct=0.0005, slip_pct=0.0002, cs=1.0, tptr=0.0)
GOLD = dict(fut='GC=F', cash='GC=F', raw=True, sess='fx1630', spread=0.20, slip=0.05, cs=100.0, tptr=0.0)
BOTS = {  # sess: 'cash' = 09:30-15:55 NY bar, signal at 15:56; 'fx1630' = 16:30-to-16:30 NY day, signal at 16:31
 # Nov 29 21:15 UTC: histdata DST bug fixed -> only US500 %R2 still passes. USTEC IBS, USTEC 5-day low, US500 IBS<0.1, Gold 3-down, USTEC RSI3 removed.
 # Nov 29 21:55 UTC: price-level fix (baskets sized at today's index level) -> US500 %R2 fails (2012-23 drop $603), removed.
 # corrected-data passers (audit passed, price-level scaled): IBS long drop $258, IBS<0.1 all-day drop $245; together $403 -> each has its own -$300 kill
 'US500 IBS long DCA': dict(code='I', group='indices', slug='I_us500_ibs_long', fut='ES=F', cash='^GSPC', sess='cash', sig='ibs', dirm='long', step=0.25, stepm=1.5, ne=2, lots=[0.14, 0.14, 0.14], tp=0.5, stop=0.0, tptr=0.0, exit='sigoff', addm=0, spread=0.40, slip=0.10, cs=1.0),
 # Nov 29 22:40 UTC: full %R re-optimisation (3,000 settings, today's prices, audit passed): 5 of 16 pass all checks; best two added.
 'US500 %R2-80 calm DCA': dict(code='A', group='indices', slug='A_us500_wr2_80_calm', fut='ES=F', cash='^GSPC', sess='cash', sig='wr', n=2, thr=80, filt='calm', dirm='both', win='once', step=0.15, stepm=1.0, ne=2, lots=[0.14, 0.21, 0.32], tp=0.5, stop=3.0, tptr=0.0, exit='sigoff', addm=0, spread=0.40, slip=0.10, cs=1.0),
 'US500 %R2-80 calm 5-day DCA': dict(code='B', group='indices', slug='B_us500_wr2_80_calm_5day', fut='ES=F', cash='^GSPC', sess='cash', sig='wr', n=2, thr=80, filt='calm', dirm='both', win='once', step=0.6, stepm=1.5, ne=1, lots=[0.14, 0.28], tp=0.5, stop=3.0, tptr=0.0, exit='5day', addm=0, spread=0.40, slip=0.10, cs=1.0),
 'USTEC %R5-90 calm DCA': dict(code='U', group='indices', slug='U_ustec_wr5_90_calm', fut='NQ=F', cash='^NDX', sess='cash', sig='wr', n=5, thr=90, filt='calm', dirm='long', win='day', step=0.6, stepm=1.0, ne=1, lots=[0.05, 0.10], tp=0.3, stop=1.5, tptr=0.0, exit='none', addm=1, spread=1.12, slip=0.30, cs=1.0),
 'US500 5-day-low DCA': dict(code='L', group='indices', slug='L_us500_5day_low', fut='ES=F', cash='^GSPC', sess='cash', sig='low5', dirm='both', win='once', step=0.25, stepm=1.0, ne=1, lots=[0.14, 0.21], tp=0.3, stop=0.0, tptr=0.0, exit='5day', addm=1, spread=0.40, slip=0.10, cs=1.0),
 'Gold IBS long DCA (390-min cap)': dict(code='G', group='gold', slug='G_gold_ibs_long', fut='GC=F', cash='GC=F', raw=True, sess='fx1630', sig='ibs', dirm='long', win='once', step=0.6, stepm=1.0, ne=1, lots=[0.01, 0.02], tp=0.2, stop=1.5, tptr=0.0, exit='eod', addm=1, spread=0.20, slip=0.05, cs=100.0),
 'US500 Turnaround Tuesday DCA': dict(code='W', group='indices', slug='W_us500_turnaround_tue', fut='ES=F', cash='^GSPC', sess='cash', sig='turn_tue', dirm='long', win='day', step=0.6, stepm=1.0, ne=1, lots=[0.14, 0.28], tp=0.5, stop=3.0, tptr=0.0, exit='5day', addm=1, spread=0.40, slip=0.10, cs=1.0),
 'US500 2-signal dip DCA': dict(code='D', group='indices', slug='D_us500_2signal_dip', fut='ES=F', cash='^GSPC', sess='cash', sig='dip2', filt='calm', dirm='long', win='once', step=0.4, stepm=1.5, ne=1, lots=[0.14, 0.28], tp=0.5, stop=3.0, tptr=0.0, exit='sigoff', addm=1, spread=0.40, slip=0.10, cs=1.0),
 'US500 3-signal quick dip DCA': dict(code='Q', group='indices', slug='Q_us500_3signal_quick_dip', fut='ES=F', cash='^GSPC', sess='cash', sig='dip3', filt='calm', dirm='long', win='day', step=0.15, stepm=1.5, ne=0, lots=[0.14], tp=0.15, stop=0.0, tptr=0.0, exit='sigoff', addm=1, spread=0.40, slip=0.10, cs=1.0),
 'US500 IBS<0.1 all-day DCA': dict(code='T', group='indices', slug='T_us500_ibs10_allday', fut='ES=F', cash='^GSPC', sess='cash', sig='ibs10', dirm='long', win='day', step=0.4, stepm=1.0, ne=1, lots=[0.14, 0.28], tp=0.5, stop=3.0, tptr=0.0, exit='5day', spread=0.40, slip=0.10, cs=1.0),
 # Nov 30 wider search: forex passers (small, ~$20-80/yr at 0.01 lot) and extra gold same-day versions
 'USTEC VIX reversal quick DCA': dict(code='V', group='indices', slug='V_ustec_vix_reversal', fut='NQ=F', cash='^NDX', sess='cash', sig='vix_rev', dirm='long', win='once', step=0.10, stepm=1.5, ne=2, lots=[0.05, 0.05, 0.05], tp=0.15, stop=3.0, tptr=0.0, exit='sigoff', addm=1, spread=1.12, slip=0.30, cs=1.0),
 'US500 2-signal dip VIX-calm quick DCA': dict(code='E', group='indices', slug='E_us500_2signal_dip_vix', fut='ES=F', cash='^GSPC', sess='cash', sig='dip2', filt='vixlo', dirm='long', win='once', step=0.15, stepm=1.0, ne=1, lots=[0.14, 0.14], tp=0.3, stop=0.0, tptr=0.0, exit='sigoff', addm=0, spread=0.40, slip=0.10, cs=1.0),
 # Nov 30 US stocks (remote/stocks_daily/, daily-bar worst-case engine, Yahoo vs Nasdaq audit passed). 1 share = 1 lot; cost 0.05% spread + 0.02% slip (assumed)
 'MSFT 3-signal quick dip DCA': dict(code='S1', group='stocks', slug='S1_msft_3signal_quick_dip', **STK('MSFT'), sig='dip3', filt='calm', dirm='long', win='day', step=0.15, stepm=1.5, ne=0, lots=[1.0], tp=0.15, stop=0.0, exit='sigoff', addm=1),
 'META 3-signal quick dip DCA': dict(code='S2', group='stocks', slug='S2_meta_3signal_quick_dip', **STK('META'), sig='dip3', filt='calm', dirm='long', win='day', step=0.15, stepm=1.5, ne=0, lots=[1.0], tp=0.15, stop=0.0, exit='sigoff', addm=1),
 'NVDA IBS<0.1 all-day DCA': dict(code='S3', group='stocks', slug='S3_nvda_ibs10_allday', **STK('NVDA'), sig='ibs10', dirm='long', win='day', step=0.4, stepm=1.0, ne=1, lots=[1.0, 2.0], tp=0.5, stop=3.0, exit='5day', addm=0),
 'MSFT IBS DCA': dict(code='S4', group='stocks', slug='S4_msft_ibs', **STK('MSFT'), sig='ibs', dirm='long', win='once', step=0.6, stepm=1.0, ne=2, lots=[1.0, 1.0, 1.0], tp=0.5, stop=1.5, exit='sigoff', addm=0),
 'NVDA 2-signal dip DCA': dict(code='S5', group='stocks', slug='S5_nvda_2signal_dip', **STK('NVDA'), sig='dip2', dirm='long', win='once', step=0.4, stepm=1.0, ne=2, lots=[1.0, 1.0, 1.0], tp=0.5, stop=3.0, exit='sigoff', addm=0),
 'EURUSD RSI2 2-day DCA': dict(code='F1', group='forex', slug='F1_eurusd_rsi2_2day', **FX('EURUSD', 0.00012), sig='rsi2', dirm='both', win='once', step=0.15, stepm=1.5, ne=2, lots=[0.01, 0.02, 0.02], tp=0.3, stop=0.0, exit='2day', addm=1),
 'EURUSD %R10 next-open DCA': dict(code='F2', group='forex', slug='F2_eurusd_wr10_nextopen', **FX('EURUSD', 0.00012), sig='wr', n=10, thr=90, dirm='long', win='day', step=0.10, stepm=1.5, ne=3, lots=[0.01, 0.02, 0.04, 0.08], tp=0.3, stop=0.0, exit='nextopen', addm=0),
 'GBPUSD 5-day-low next-open DCA': dict(code='F3', group='forex', slug='F3_gbpusd_low5_nextopen', **FX('GBPUSD', 0.00015), sig='low5', dirm='both', win='once', step=0.15, stepm=1.0, ne=2, lots=[0.01, 0.02, 0.04], tp=0.2, stop=3.0, exit='nextopen', addm=1),
 'GBPUSD RSI3 calm 2-day DCA': dict(code='F4', group='forex', slug='F4_gbpusd_rsi3_calm_2day', **FX('GBPUSD', 0.00015), sig='rsi3', filt='calm', dirm='both', win='day', step=0.40, stepm=1.0, ne=2, lots=[0.01, 0.02, 0.04], tp=0.3, stop=1.0, exit='2day', addm=1),
 # Nov 30 FX crosses search (remote/fx_more_oil/): 8 small passers, shadow. cs = USD per 1.0 price unit per lot (Nov 2026 rates)
 'USDCHF Friday-dip next-open DCA': dict(code='F5', group='forex', slug='F5_usdchf_fridip_a', **FX('USDCHF', 0.00018, 119217.9, 0.00003), sig='fri_dip', dirm='long', win='once', step=0.10, stepm=1.0, ne=2, lots=[0.01, 0.02, 0.04], tp=0.15, stop=0.0, exit='nextopen', addm=1),
 'USDCHF Friday-dip next-open DCA v2': dict(code='F6', group='forex', slug='F6_usdchf_fridip_b', **FX('USDCHF', 0.00018, 119217.9, 0.00003), sig='fri_dip', dirm='long', win='once', step=0.15, stepm=1.0, ne=1, lots=[0.01, 0.02], tp=0.2, stop=1.5, exit='nextopen', addm=1),
 'GBPJPY Friday-dip calm DCA': dict(code='F7', group='forex', slug='F7_gbpjpy_fridip_calm', **FX('GBPJPY', 0.03, 626.17, 0.004), sig='fri_dip', filt='calm', dirm='long', win='day', step=0.15, stepm=1.0, ne=1, lots=[0.01, 0.02], tp=0.15, stop=1.5, exit='sigoff', addm=1),
 'EURGBP candle-reversal DCA': dict(code='F8', group='forex', slug='F8_eurgbp_candle_rev', **FX('EURGBP', 0.00015, 132100.0), sig='candle_rev_trend', dirm='both', win='day', step=0.25, stepm=1.0, ne=3, lots=[0.01, 0.02, 0.02, 0.03], tp=0.2, stop=3.0, exit='sigoff', addm=1),
 'EURAUD IBS<0.1 next-open DCA': dict(code='F9', group='forex', slug='F9_euraud_ibs10', **FX('EURAUD', 0.00026, 67730.0, 0.00004), sig='ibs10', dirm='long', win='once', step=0.15, stepm=1.0, ne=3, lots=[0.01, 0.02, 0.04, 0.08], tp=0.1, stop=1.5, exit='nextopen', addm=1),
 'EURAUD Friday-dip next-open DCA': dict(code='F10', group='forex', slug='F10_euraud_fridip', **FX('EURAUD', 0.00026, 67730.0, 0.00004), sig='fri_dip', dirm='long', win='once', step=0.10, stepm=1.0, ne=2, lots=[0.01, 0.02, 0.04], tp=0.15, stop=0.0, exit='nextopen', addm=1),
 'EURAUD IBS+RSI2 next-day DCA': dict(code='F11', group='forex', slug='F11_euraud_ibs_rsi2', **FX('EURAUD', 0.00026, 67730.0, 0.00004), sig='ibs_rsi2', dirm='both', win='once', step=0.10, stepm=1.5, ne=2, lots=[0.01, 0.02, 0.02], tp=0.1, stop=1.0, exit='nextdec', addm=1),
 'GBPAUD 5-day-low DCA': dict(code='F12', group='forex', slug='F12_gbpaud_low5', **FX('GBPAUD', 0.00032, 67730.0, 0.00004), sig='low5', dirm='long', win='day', step=0.4, stepm=1.0, ne=3, lots=[0.01, 0.01, 0.01, 0.01], tp=0.2, stop=1.0, exit='sigoff', addm=1),
 'Gold IBS same-day DCA v1': dict(code='G1', group='gold', slug='G1_gold_ibs_sameday', **GOLD, sig='ibs', dirm='long', win='once', step=0.4, stepm=1.5, ne=1, lots=[0.01, 0.02], tp=0.3, stop=0.0, exit='eod', addm=0),
 'Gold IBS same-day DCA v2': dict(code='G2', group='gold', slug='G2_gold_ibs_sameday_4orders', **GOLD, sig='ibs', dirm='long', win='once', step=0.4, stepm=1.5, ne=3, lots=[0.01, 0.02, 0.04, 0.08], tp=0.3, stop=1.0, exit='eod', addm=0),
 'Gold IBS same-day quick DCA v3': dict(code='G3', group='gold', slug='G3_gold_ibs_sameday_quick', **GOLD, sig='ibs', dirm='long', win='once', step=0.4, stepm=1.0, ne=3, lots=[0.01, 0.01, 0.01, 0.01], tp=0.1, stop=3.0, exit='eod', addm=1),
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
    if name in ('dip2', 'dip3'):  # at least 2 (or 3) of 8 US500 dip signals agree (all long, above the 200-day average)
        parts = [signal(k, D, up, dn, dict(n=2, thr=80)) for k in ('wr', 'ibs', 'ibs10', 'low5', 'down3', 'turn_tue')]
        r2 = rsi(c, 2)
        parts.append(np.where((r2 < 10).values & up, 1, 0))
        r3 = ((r2 < r2.shift()) & (r2.shift() < r2.shift(2)) & (r2.shift(2) < 60) & (r2 < 10)).values
        parts.append(np.where(r3 & up, 1, 0))
        return np.where(sum(np.clip(p, 0, 1) for p in parts) >= (3 if name == 'dip3' else 2), 1, 0)
    if name == 'turn_tue':  # Monday closes down, above the 200-day average -> buy (basket can open any time Tuesday)
        return np.where((D.index.dayofweek == 0) & (c < c.shift()).values & up, 1, 0)
    if name == 'ibs10': return np.where((ibs < 0.1) & up, 1, np.where((ibs > 0.9) & dn, -1, 0))
    if name == 'wr2':
        wr = ((h.rolling(2).max() - c) / (h.rolling(2).max() - l.rolling(2).min()).replace(0, np.nan) * -100).values
        return np.where((wr < -90) & up, 1, np.where((wr > -10) & dn, -1, 0))
    if name == 'low5': return np.where((c <= l.rolling(5).min().shift()).values & up, 1, np.where((c >= h.rolling(5).max().shift()).values & dn, -1, 0))
    if name == 'vix_rev':  # VIX spiked (>1.15x its 10-day average) then fell >5% the next day; uses only VIX closes BEFORE day d
        v = yahoo('^VIX', '1d', '2y').c; v.index = pd.DatetimeIndex(v.index).tz_localize('UTC').tz_convert('America/New_York').tz_localize(None).normalize()
        v = v[~v.index.duplicated(keep='last')]; rev = ((v / v.rolling(10).mean()).shift() > 1.15) & (v.pct_change() < -0.05)
        pos = np.searchsorted(v.index.values, D.index.values, side='left') - 1
        r = np.where(pos >= 0, rev.values[np.clip(pos, 0, None)], False)
        return np.where(r & up, 1, 0)
    if name == 'fri_dip': return np.where((D.index.dayofweek == 4) & (c < c.shift()).values & up, 1, 0)
    if name == 'ibs_rsi2':
        r = rsi(c, 2).values; return np.where((ibs < 0.25) & (r < 20) & up, 1, np.where((ibs > 0.75) & (r > 80) & dn, -1, 0))
    if name == 'candle_rev_trend':  # tradingagents analytics.candles (copied as candles.py)
        from candles import detect_patterns, candle_features
        DD = D[['Open', 'High', 'Low', 'Close']]; P_ = detect_patterns(DD); f = candle_features(DD)
        bull = (P_.hammer | P_.bull_engulfing | P_.key_reversal_up | P_.morning_star).values; bear = (P_.shooting_star | P_.bear_engulfing | P_.key_reversal_down | P_.evening_star).values
        return np.where(bull & f.at_10d_low.values & up, 1, np.where(bear & f.at_10d_high.values & dn, -1, 0))
    if name == 'rsi2':
        r = rsi(c, 2).values; return np.where((r < 10) & up, 1, np.where((r > 90) & dn, -1, 0))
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
    if b.get('filt') == 'vixlo':  # prior-day VIX close below its 70th percentile of the last 252 days (research F_pct_lo)
        v = yahoo('^VIX', '1d', '2y').c; v.index = pd.DatetimeIndex(v.index).tz_localize('UTC').tz_convert('America/New_York').tz_localize(None).normalize()
        v = v[~v.index.duplicated(keep='last')]; pc = v.rolling(252).rank(pct=True)
        pos = np.searchsorted(v.index.values, D.index.values, side='left') - 1
        sig = np.where((pos >= 0) & (pc.values[np.clip(pos, 0, None)] < 0.7), sig, 0)
    if b['dirm'] == 'long': sig = np.where(sig > 0, sig, 0)
    tr = pd.concat([h - l, (h - c.shift()).abs(), (l - c.shift()).abs()], axis=1).max(axis=1).rolling(14).mean().fillna(0).values
    exL = (c > h.shift()).values; exS = (c < l.shift()).values; trend = np.where(up, 1.0, np.where(dn, -1.0, 0.0))
    M = m1[m1.index >= pd.Timestamp(START)]
    if len(M) == 0: return {'bot': name, 'note': 'no bars yet'}
    t = M.index.values.astype('datetime64[m]').astype(np.int64); dt = (pd.DatetimeIndex(D['last']) + pd.Timedelta(minutes=1)).values.astype('datetime64[m]').astype(np.int64)
    di = np.searchsorted(dt, t, side='right') - 1; ok = di >= 0; dic = np.clip(di, 0, None); since = np.where(ok, t - dt[dic], 10**9)
    s = np.where(ok, sig[dic], 0).astype(float); allow = ok & (since < 5) if b.get('win', 'once') == 'once' else ok; dec0 = ok & (since == 0)
    z = np.zeros(len(t), np.bool_)
    eL, eS = (dec0 & exL[dic], dec0 & exS[dic]) if b['exit'] == 'sigoff' else ((dec0, dec0) if b['exit'] == 'nextdec' else (z, z))
    atr = np.where(ok, tr[dic], 0.0); ad = np.where(ok, trend[dic], 0.0)
    rec = np.zeros((5000, 4)); L = np.zeros(12); L[:len(b['lots'])] = b['lots']
    r = run2(M.o.values, M.h.values, M.l.values, M.c.values, s, allow, ad, eL, eS, atr, 0, len(t), b['step'], b['stepm'], L, b['ne'], b['tp'], b['stop'], {'5day': 7200, 'eod': 390, 'nextopen': 1000, '2day': 2000}.get(b['exit'], 0),
             b['cs'], (b['spread'] if 'spread_pct' not in b else float(M.c.iloc[-1]) * b['spread_pct']), (b['slip'] if 'slip_pct' not in b else float(M.c.iloc[-1]) * b['slip_pct']), 3000.0, rec, b.get('addm', 1), 0.0, 0.0, b['tptr'], z, z)
    bs = [dict(opened=str(M.index[int(x[0])]), closed=str(M.index[int(x[1])]), orders=int(x[3]), pnl=round(float(x[2]), 2)) for x in rec[:r[6]]]
    realized = sum(x['pnl'] for x in bs)
    last = D.iloc[-1]; today = int(sig[-1])
    return {'bot': name, 'baskets': bs, 'realized': round(realized, 2), 'open_basket': bool(r[5]), 'total_incl_open': round(float(r[0]), 2),
            'wins': int(sum(x['pnl'] > 0 for x in bs)), 'max_drop': round(float(r[1]), 2),
            'last_session': str(D.index[-1].date()), 'last_signal': {1: 'BUY basket at close', -1: 'SELL basket at close', 0: 'none'}[today],
            'atr14': round(float(tr[-1]), 1), 'data_to': str(m1.index[-1]), 'killed': float(r[0]) <= KILL}
PLAN_10K = ['A', 'U', 'I', 'T', 'W']; PLAN_KILL = -700.0  # 10,000 AED plan: 5 bots on one account at min lots (cannot go smaller)
if __name__ == '__main__':
    res = []
    for n, b in BOTS.items():
        try: x = bot(n, b)
        except Exception as e: x = {'bot': n, 'error': str(e)}
        x.update(code=b['code'], group=b['group'], lots=b['lots']); res.append(x)
        d = os.path.join(HERE, b['group'], b['slug']); os.makedirs(d, exist_ok=True)
        json.dump(dict(x, start=START, kill=KILL), open(os.path.join(d, 'ledger.json'), 'w'), indent=1)
    plan = [x for x in res if x['code'] in PLAN_10K]; pt = round(sum(x.get('total_incl_open', 0) for x in plan), 2)
    os.makedirs(os.path.join(HERE, 'plan_10k_aed'), exist_ok=True)
    json.dump({'start': START, 'bots': PLAN_10K, 'total_incl_open': pt, 'kill': PLAN_KILL, 'killed': pt <= PLAN_KILL,
               'per_bot': {x['code']: x.get('total_incl_open', 0) for x in plan}}, open(os.path.join(HERE, 'plan_10k_aed', 'ledger.json'), 'w'), indent=1)
    out = {'start': START, 'kill_each': KILL, 'groups': {g: [x['code'] + ' ' + x['bot'] for x in res if x['group'] == g] for g in ('indices', 'stocks', 'forex', 'gold')},
           'bots': res, 'plan_10k_aed_total': pt}
    # board files: one per market group, one row per bot (read by the Paper Trading Board refresh)
    PG = os.path.join(os.path.dirname(HERE), 'paper_groups'); os.makedirs(PG, exist_ok=True)
    MK = {'I': 'US500', 'A': 'US500', 'B': 'US500', 'U': 'USTEC', 'L': 'US500', 'W': 'US500', 'D': 'US500', 'T': 'US500', 'Q': 'US500', 'V': 'USTEC', 'E': 'US500', 'G': 'XAUUSD (gold)', 'G1': 'XAUUSD (gold)', 'G2': 'XAUUSD (gold)', 'G3': 'XAUUSD (gold)', 'F1': 'EURUSD', 'F2': 'EURUSD', 'F3': 'GBPUSD', 'F4': 'GBPUSD', 'F5': 'USDCHF', 'F6': 'USDCHF', 'F7': 'GBPJPY', 'F8': 'EURGBP', 'F9': 'EURAUD', 'F10': 'EURAUD', 'F11': 'EURAUD', 'F12': 'GBPAUD', 'S1': 'MSFT', 'S2': 'META', 'S3': 'NVDA', 'S4': 'MSFT', 'S5': 'NVDA'}
    now = pd.Timestamp.utcnow().strftime('%Y-%m-%d %H:%M')
    for g, title in (('indices', 'Indices'), ('stocks', 'Stocks'), ('forex', 'Forex'), ('gold', 'Gold')):  # one file per market group
        rows = []
        for x in res:
            if x['group'] != g: continue
            pnl = x.get('total_incl_open', 0.0)
            rows.append({'name': x['code'] + ' ' + x['bot'], 'market': MK.get(x['code'], ''), 'size': ' + '.join(f'{v:g}' for v in x['lots']) + ' lot',
                         'status': 'Stopped' if x.get('killed') else ('Shadow' if x['code'].startswith(('G', 'F', 'S')) else 'Active'),
                         'today': x.get('last_signal', 'no data'), 'open': 'Open basket' if x.get('open_basket') else 'Flat',
                         'trades': len(x.get('baskets', [])), 'won': x.get('wins', 0), 'pnl_usd': pnl, 'drawdown_usd': x.get('max_drop', 0.0), 'kill_usd': KILL})
        json.dump({'group': title, 'updated_utc': now, 'bots': rows}, open(os.path.join(PG, g + '.json'), 'w'), indent=1)
    json.dump(out, open(os.path.join(HERE, 'ledger.json'), 'w'), indent=1); print(json.dumps(out, indent=1)[:2000])

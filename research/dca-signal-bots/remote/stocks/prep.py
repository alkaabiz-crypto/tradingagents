# Build per-market minute arrays + daily signals from tradingagents skills (candle brain, analyst indicators, lab dip/trend rules).
import numpy as np, pandas as pd, sys, zipfile, glob
sys.path.insert(0, '/home/user/ta_sju')
from tradingagents.analytics.candles import detect_patterns, candle_features

def load_hd(p):
    out = []
    for f in sorted(glob.glob(f'fx/{p}_*.zip')):
        try:
            z = zipfile.ZipFile(f); n = [x for x in z.namelist() if x.endswith('.csv')][0]
            out.append(pd.read_csv(z.open(n), sep=';', header=None, usecols=[0, 1, 2, 3, 4]))
        except Exception as ex: print('skip', f, ex)
    d = pd.concat(out); t = pd.to_datetime(d[0], format='%Y%m%d %H%M%S')
    # histdata stamps are New York local time WITH daylight saving (verified: July open spike at 14:30 'UTC' under +5h)
    t = pd.DatetimeIndex(t).tz_localize('America/New_York', ambiguous='NaT', nonexistent='shift_forward').tz_convert('UTC').tz_localize(None)
    keep = ~t.isna(); d = d[keep]; t = t[keep]
    X = pd.DataFrame({'o': d[1].values, 'h': d[2].values, 'l': d[3].values, 'c': d[4].values}, index=t).sort_index()
    return X[~X.index.duplicated()]

def load_bn(p='BTC'):
    out = []
    for f in sorted(glob.glob(f"bn/{'ETHUSDT' if p=='ETH' else 'BTCUSDT'}-1m-*.zip")):
        z = zipfile.ZipFile(f); n = z.namelist()[0]
        d = pd.read_csv(z.open(n), header=None, usecols=[0, 1, 2, 3, 4])
        if d.iloc[0, 0] == 'open_time' or isinstance(d.iloc[0, 0], str): d = d.iloc[1:].astype(float)
        ts = d[0].astype(np.int64); ts = np.where(ts > 1e14, ts // 1000, ts)
        out.append(pd.DataFrame({'o': d[1].values, 'h': d[2].values, 'l': d[3].values, 'c': d[4].values}, index=pd.to_datetime(ts, unit='ms')))
    X = pd.concat(out).sort_index(); return X[~X.index.duplicated()].astype(float)

STK = ['AAPL', 'MSFT', 'NVDA', 'AMZN', 'GOOGL', 'META', 'TSLA', 'NFLX', 'AMD', 'JPM', 'SPY', 'QQQ']
def load_alp(p):
    # Alpaca 1-min bars (adjustment=all), stamps UTC; saved by alpaca_dl.py as alp/{p}.csv.gz
    d = pd.read_csv(f'alp/{p}.csv.gz'); t = pd.to_datetime(d.t, utc=True).dt.tz_localize(None)
    X = pd.DataFrame({'o': d.o.values, 'h': d.h.values, 'l': d.l.values, 'c': d.c.values}, index=pd.DatetimeIndex(t)).sort_index()
    X = X[~X.index.duplicated()]
    ny = X.index.tz_localize('UTC').tz_convert('America/New_York'); m = ny.hour * 60 + ny.minute
    return X[(m >= 570) & (m < 960) & (ny.dayofweek < 5)]  # regular hours 09:30-15:59 NY only

def rsi(c, n):
    d = c.diff(); up = d.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean(); dn = (-d.clip(upper=0)).ewm(alpha=1 / n, adjust=False).mean()
    return 100 - 100 / (1 + up / dn)

def brain(D, horizon=2, min_n=15, tmin=1.5):
    """Walk-forward candle brain: per pattern x trend context, the edge of the 2-day move vs base using only
    outcomes known by each day. Direction = sign of the strongest active pattern with |t|>=tmin."""
    P = detect_patterns(D); f = candle_features(D)
    fwd = D.Close.shift(-horizon) / D.Close - 1
    known_fwd = fwd.shift(horizon)  # outcome of signal at d-h, known at d
    base_cnt = known_fwd.notna().cumsum(); base_sum = known_fwd.fillna(0).cumsum()
    base_mean = base_sum / base_cnt.replace(0, np.nan)
    best_t = pd.Series(0.0, index=D.index); best_dir = pd.Series(0.0, index=D.index)
    for p in P.columns:
        for tr in (1, -1):
            m = P[p] & (f.trend_200 == tr)
            x = known_fwd.where(m.shift(horizon, fill_value=False))
            n = x.notna().cumsum(); s1 = x.fillna(0).cumsum(); s2 = (x.fillna(0) ** 2).cumsum()
            mean = s1 / n.replace(0, np.nan); var = (s2 - n * mean ** 2) / (n - 1).replace(0, np.nan)
            neff = (n / horizon).clip(lower=1)
            t = (mean - base_mean) / np.sqrt(var / neff)
            t = t.where((n >= min_n) & m).fillna(0)
            better = t.abs() > best_t.abs()
            best_t = best_t.where(~better, t); best_dir = best_dir.where(~better, np.sign(t))
    return best_dir.where(best_t.abs() >= tmin, 0.0)

def signals(D):
    o, h, l, c = D.Open, D.High, D.Low, D.Close
    S = {}
    s200 = c.rolling(200).mean(); s50 = c.rolling(50).mean(); up = c > s200; dn = c < s200
    ibs = (c - l) / (h - l).replace(0, np.nan)
    S['ibs'] = np.where((ibs < 0.2) & up, 1, np.where((ibs > 0.8) & dn, -1, 0))
    S['low10'] = np.where((c <= c.rolling(10).min()) & up, 1, np.where((c >= c.rolling(10).max()) & dn, -1, 0))
    wr = (h.rolling(2).max() - c) / (h.rolling(2).max() - l.rolling(2).min()).replace(0, np.nan) * -100
    S['wr2'] = np.where((wr < -90) & up, 1, np.where((wr > -10) & dn, -1, 0))
    r2 = rsi(c, 2)
    S['rsi2'] = np.where((r2 < 10) & up, 1, np.where((r2 > 90) & dn, -1, 0))
    r3 = (r2 < r2.shift()) & (r2.shift() < r2.shift(2)) & (r2.shift(2) < 60) & (r2 < 10)
    r3s = (r2 > r2.shift()) & (r2.shift() > r2.shift(2)) & (r2.shift(2) > 40) & (r2 > 90)
    S['connorsR3'] = np.where(r3 & up, 1, np.where(r3s & dn, -1, 0))
    P = detect_patterns(D); f = candle_features(D)
    bullrev = P.hammer | P.bull_engulfing | P.key_reversal_up | P.morning_star
    bearrev = P.shooting_star | P.bear_engulfing | P.key_reversal_down | P.evening_star
    S['candle_rev'] = np.where(bullrev & f.at_10d_low, 1, np.where(bearrev & f.at_10d_high, -1, 0))
    S['candle_rev_trend'] = np.where(bullrev & f.at_10d_low & up, 1, np.where(bearrev & f.at_10d_high & dn, -1, 0))
    S['candle_brain'] = brain(D).values
    r14 = rsi(c, 14)
    S['rsi14'] = np.where(r14 < 30, 1, np.where(r14 > 70, -1, 0))
    m20 = c.rolling(20).mean(); sd = c.rolling(20).std()
    S['boll'] = np.where(c < m20 - 2 * sd, 1, np.where(c > m20 + 2 * sd, -1, 0))
    e12 = c.ewm(span=12, adjust=False).mean(); e26 = c.ewm(span=26, adjust=False).mean(); macd = e12 - e26; ms = macd.ewm(span=9, adjust=False).mean()
    S['macd_trend'] = np.where((macd > ms) & (c > s50), 1, np.where((macd < ms) & (c < s50), -1, 0))
    S['sma_trend'] = np.sign(s50 - s200).fillna(0).values
    e10 = c.ewm(span=10, adjust=False).mean()
    S['ema10_pull'] = np.where((c < e10) & (e10 > s50) & (s50 > s200), 1, np.where((c > e10) & (e10 < s50) & (s50 < s200), -1, 0))
    S['ibs10'] = np.where((ibs < 0.1) & up, 1, np.where((ibs > 0.9) & dn, -1, 0))
    S['ibs_any'] = np.where(ibs < 0.2, 1, np.where(ibs > 0.8, -1, 0))  # no trend filter
    wr10 = (h.rolling(10).max() - c) / (h.rolling(10).max() - l.rolling(10).min()).replace(0, np.nan) * -100
    S['wr10'] = np.where((wr10 < -90) & up, 1, np.where((wr10 > -10) & dn, -1, 0))
    r3_ = rsi(c, 3)
    S['rsi3'] = np.where((r3_ < 15) & up, 1, np.where((r3_ > 85) & dn, -1, 0))
    dnd = (c < c.shift()); upd = (c > c.shift())
    S['down3'] = np.where(dnd & dnd.shift(fill_value=False) & dnd.shift(2, fill_value=False) & up, 1, np.where(upd & upd.shift(fill_value=False) & upd.shift(2, fill_value=False) & dn, -1, 0))
    S['low5'] = np.where((c <= l.rolling(5).min().shift()) & up, 1, np.where((c >= h.rolling(5).max().shift()) & dn, -1, 0))
    S['gapdn'] = np.where((o < l.shift()) & (ibs < 0.5) & up, 1, np.where((o > h.shift()) & (ibs > 0.5) & dn, -1, 0))
    S['ibs_rsi2'] = np.where((ibs < 0.25) & (r2 < 20) & up, 1, np.where((ibs > 0.75) & (r2 > 80) & dn, -1, 0))
    S['nr4'] = P.nr4.astype(float).values  # marker only; direction set intraday by the breakout
    # calendar / session edges (decided at the close)
    dow = D.index.dayofweek; upn = up.values; dnn = dn.values
    S['overnight'] = np.where(upn, 1, np.where(dnn, -1, 0)) * 1.0
    S['turn_tue'] = np.where((dow == 0) & (c < c.shift()).values & upn, 1, 0)
    S['fri_dip'] = np.where((dow == 4) & (c < c.shift()).values & upn, 1, 0)
    mon = pd.Series(D.index.to_period('M'), index=D.index)
    rk = mon.groupby(mon).cumcount(ascending=False).values  # 0 = last trading day of month
    S['tom'] = np.where((rk == 3) & upn, 1, 0)  # buy 4th-last day close, hold into new month
    S['mid_short'] = np.where((pd.Series(D.index.day, index=D.index).between(14, 18)).values & (c > c.shift()).values & dnn, -1, 0)
    S = {k: np.nan_to_num(np.asarray(v, dtype=np.float64)) for k, v in S.items()}
    # signal-off exits (at a decision time): long exits when close > prior high, short when close < prior low
    exL = (c > h.shift()).values; exS = (c < l.shift()).values
    tr = np.sign(c - s200).fillna(0).values
    return S, exL, exS, tr

CFG = {  # decision time convention
    **{k: ('ny', '09:30', '15:55') for k in STK},
    'GRXEUR': ('Europe/Berlin', '09:00', '17:25'), 'UKXGBP': ('Europe/London', '08:00', '16:25'), 'JPXJPY': ('Asia/Tokyo', '09:00', '14:55'),
    'XAGUSD': ('ny', None, '16:30'), 'WTIUSD': ('ny', None, '14:25'), 'GBPUSD': ('ny', None, '16:30'), 'USDJPY': ('ny', None, '16:30'), 'AUDUSD': ('ny', None, '16:30'), 'ETH': ('utc', None, '00:00'),
    'SPXUSDE': ('ny', '09:30', '15:25'), 'NSXUSDE': ('ny', '09:30', '15:25'),
    'SPXUSD': ('ny', '09:30', '15:55'), 'NSXUSD': ('ny', '09:30', '15:55'),
    'XAUUSD': ('ny', None, '16:30'), 'EURUSD': ('ny', None, '16:30'), 'BCOUSD': ('ny', None, '14:25'),
    'BTC': ('utc', None, '00:00'),
    'ETXEUR': ('Europe/Berlin', '09:00', '17:25'), 'FRXEUR': ('Europe/Paris', '09:00', '17:25'), 'AUXAUD': ('Australia/Sydney', '10:00', '15:55'), 'HKXHKD': ('Asia/Hong_Kong', '09:30', '15:55'),
}

def build(p):
    X = load_alp(p) if p in STK else load_bn(p) if p in ('BTC', 'ETH') else load_hd(p[:-1] if p in ('SPXUSDE', 'NSXUSDE') else p)
    X = X['2012-01-01':]
    if p == 'GRXEUR':  # histdata GER40 file holds another index from Jun 2020 to Dec 2023 (audit Nov 29): drop it
        X = X[(X.index < '2020-06-01') | (X.index >= '2024-01-01')]
    tz, sess0, dec = CFG[p]
    TZ = {'ny': 'America/New_York'}.get(tz, tz)
    lt = X.index.tz_localize('UTC').tz_convert(TZ).tz_localize(None) if tz != 'utc' else X.index
    hh, mm = map(int, dec.split(':')); decm = hh * 60 + mm
    mins = lt.hour * 60 + lt.minute
    # trading-day label: bars at/after the decision time belong to the next day
    lab = lt.normalize() + pd.to_timedelta((mins > decm).astype(int) * 1, unit='D') if tz != 'utc' else lt.normalize()
    if p in ('BTC', 'ETH'):
        lab = lt.normalize()
    lab = pd.DatetimeIndex(lab)
    Y = X.copy(); Y['d'] = lab
    if sess0 is not None:
        s0h, s0m = map(int, sess0.split(':'))
        Y = Y[(mins >= s0h * 60 + s0m) & (mins <= decm)]
    D = Y.groupby('d').agg(Open=('o', 'first'), High=('h', 'max'), Low=('l', 'min'), Close=('c', 'last'), n=('c', 'size'))
    D = D[D.n >= (200 if p in ('BTC', 'ETH') else 60)].drop(columns='n')
    D = D[D.index.dayofweek < 5] if p not in ('BTC', 'ETH') else D
    # decision instant of each day = last bar of that day (UTC)
    lastbar = Y.groupby('d').apply(lambda g: g.index[-1]).reindex(D.index)
    dec_t = pd.DatetimeIndex(lastbar.values) + pd.Timedelta(minutes=1)
    S, exL, exS, tr = signals(D)
    tr_ = c = D.Close
    tr14 = pd.concat([D.High - D.Low, (D.High - c.shift()).abs(), (D.Low - c.shift()).abs()], axis=1).max(axis=1).rolling(14).mean().values
    t = X.index.values.astype('datetime64[m]').astype(np.int64)
    dt = dec_t.values.astype('datetime64[m]').astype(np.int64)
    di = np.searchsorted(dt, t, side='right') - 1  # index of the latest decision at or before this minute
    valid = di >= 0; dic = np.clip(di, 0, None)
    since = np.where(valid, t - dt[dic], 1e9)
    out = {'t': t, 'o': X.o.values, 'h': X.h.values, 'l': X.l.values, 'c': X.c.values, 'di': di.astype(np.int64),
           'since': since.astype(np.int64), 'dates': D.index.values.astype('datetime64[D]').astype(np.int64),
           'atr': np.where(valid, np.nan_to_num(tr14)[dic], 0.0), 'trend': np.where(valid, tr[dic], 0.0),
           'exL_d': exL, 'exS_d': exS, 'dC': D.Close.values, 'dO': D.Open.values, 'atr_d': np.nan_to_num(tr14), 'dH': D.High.values, 'dL': D.Low.values}
    for k, v in S.items(): out['D_' + k] = v
    np.savez(f'm_{p}.npz', **out)
    print(p, len(X), X.index[0], X.index[-1], 'days', len(D), {k: int((v != 0).sum()) for k, v in S.items()}, flush=True)

if __name__ == '__main__':
    for p in sys.argv[1:]: build(p)

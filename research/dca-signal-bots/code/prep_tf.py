# Intraday-bar dip signals (1h / 4h bars, UTC-aligned) with the daily 200-SMA trend. Saves m_<P>_<tf>.npz
import numpy as np, pandas as pd, sys, prep
def build(p, tf):
    X = prep.load_bn(p) if p in ('BTC', 'ETH') else prep.load_hd(p); X = X['2012-01-01':]
    B = X.resample(tf, label='left', closed='left').agg(Open=('o', 'first'), High=('h', 'max'), Low=('l', 'min'), Close=('c', 'last'), n=('c', 'size'), last=('c', lambda s: s.index[-1] if len(s) else pd.NaT))
    B = B[B.n >= (40 if tf == '1h' else 120)]
    Dd = X.c.resample('D').last().dropna(); s200 = Dd.rolling(200).mean()
    tru = (Dd > s200).shift(1).reindex(B.index, method='ffill').fillna(False).values  # yesterday's daily trend
    trd = (Dd < s200).shift(1).reindex(B.index, method='ffill').fillna(False).values
    o, h, l, c = B.Open, B.High, B.Low, B.Close
    ibs = ((c - l) / (h - l).replace(0, np.nan)).values; r2 = prep.rsi(c, 2).values; r3 = prep.rsi(c, 3).values
    S = {'ibs': np.where((ibs < 0.2) & tru, 1, np.where((ibs > 0.8) & trd, -1, 0)),
         'ibs10': np.where((ibs < 0.1) & tru, 1, np.where((ibs > 0.9) & trd, -1, 0)),
         'rsi2': np.where((r2 < 10) & tru, 1, np.where((r2 > 90) & trd, -1, 0)),
         'rsi3': np.where((r3 < 15) & tru, 1, np.where((r3 > 85) & trd, -1, 0)),
         'low5': np.where((c <= l.rolling(5).min().shift()).values & tru, 1, np.where((c >= h.rolling(5).max().shift()).values & trd, -1, 0)),
         'down3': np.where(((c < c.shift()) & (c.shift() < c.shift(2)) & (c.shift(2) < c.shift(3))).values & tru, 1,
                           np.where(((c > c.shift()) & (c.shift() > c.shift(2)) & (c.shift(2) > c.shift(3))).values & trd, -1, 0))}
    tr = pd.concat([h - l, (h - c.shift()).abs(), (l - c.shift()).abs()], axis=1).max(axis=1).rolling(14).mean()
    exL = (c > h.shift()).values; exS = (c < l.shift()).values
    dec_t = pd.DatetimeIndex(B['last'].values) + pd.Timedelta(minutes=1)
    t = X.index.values.astype('datetime64[m]').astype(np.int64); dt = dec_t.values.astype('datetime64[m]').astype(np.int64)
    di = np.searchsorted(dt, t, side='right') - 1; valid = di >= 0; dic = np.clip(di, 0, None)
    since = np.where(valid, t - dt[dic], 1e9); trend = np.where(tru, 1.0, np.where(trd, -1.0, 0.0))
    out = {'t': t, 'o': X.o.values, 'h': X.h.values, 'l': X.l.values, 'c': X.c.values, 'di': di.astype(np.int64), 'since': since.astype(np.int64),
           'dates': np.arange(len(B)), 'atr': np.where(valid, np.nan_to_num(tr.values)[dic], 0.0), 'trend': np.where(valid, trend[dic], 0.0),
           'exL_d': exL, 'exS_d': exS, 'atr_d': np.nan_to_num(tr.values), 'dH': h.values, 'dL': l.values, 'dC': c.values, 'dO': o.values}
    for k, v in S.items(): out['D_' + k] = np.nan_to_num(np.asarray(v, dtype=np.float64))
    np.savez(f'm_{p}_{tf}.npz', **out); print(p, tf, len(B), {k: int((v != 0).sum()) for k, v in S.items()}, flush=True)
if __name__ == '__main__':
    tf = sys.argv[1]
    for p in sys.argv[2:]: build(p, tf)

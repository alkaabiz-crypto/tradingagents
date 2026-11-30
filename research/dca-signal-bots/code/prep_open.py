# Gap-fade signals decided at the cash open (first bar of the session). Saves m_<P>O.npz
import numpy as np, pandas as pd, sys, prep
def build(p):
    X = prep.load_hd(p)['2012-01-01':]
    tz, sess0, dec = prep.CFG[p]; TZ = {'ny': 'America/New_York'}.get(tz, tz)
    lt = X.index.tz_localize('UTC').tz_convert(TZ).tz_localize(None); mins = lt.hour * 60 + lt.minute
    s0 = sum(int(a) * b for a, b in zip(sess0.split(':'), (60, 1))); de = sum(int(a) * b for a, b in zip(dec.split(':'), (60, 1)))
    k = (mins >= s0) & (mins <= de); Y = X[k].copy(); Y['d'] = lt[k].normalize()
    D = Y.groupby('d').agg(Open=('o', 'first'), High=('h', 'max'), Low=('l', 'min'), Close=('c', 'last'), n=('c', 'size'))
    first = Y.groupby('d').apply(lambda g: g.index[0])
    D = D[(D.n >= 60) & (D.index.dayofweek < 5)]; first = first.reindex(D.index)
    c = D.Close; tr = pd.concat([D.High - D.Low, (D.High - c.shift()).abs(), (D.Low - c.shift()).abs()], axis=1).max(axis=1).rolling(14).mean().shift()
    up = (c > c.rolling(200).mean()).shift(fill_value=False).values; dn = (c < c.rolling(200).mean()).shift(fill_value=False).values
    g = ((D.Open - c.shift()) / tr).values
    S = {}
    for kk, th in (('gap10', .10), ('gap25', .25), ('gap50', .5)):
        S[kk] = np.where(g < -th, 1, np.where(g > th, -1, 0))
        if kk != 'gap10': S[kk + 't'] = np.where((g < -th) & up, 1, np.where((g > th) & dn, -1, 0))
    dec_t = pd.DatetimeIndex(first.values)
    t = X.index.values.astype('datetime64[m]').astype(np.int64); dt = dec_t.values.astype('datetime64[m]').astype(np.int64)
    di = np.searchsorted(dt, t, side='right') - 1; valid = di >= 0; dic = np.clip(di, 0, None)
    since = np.where(valid, t - dt[dic], 1e9)
    trend = np.where(up, 1.0, np.where(dn, -1.0, 0.0))
    nd = len(D); F = np.zeros(nd, bool)
    out = {'t': t, 'o': X.o.values, 'h': X.h.values, 'l': X.l.values, 'c': X.c.values, 'di': di.astype(np.int64), 'since': since.astype(np.int64),
           'dates': D.index.values.astype('datetime64[D]').astype(np.int64), 'atr': np.where(valid, np.nan_to_num(tr.values)[dic], 0.0),
           'trend': np.where(valid, trend[dic], 0.0), 'exL_d': F, 'exS_d': F, 'atr_d': np.nan_to_num(tr.values), 'dH': D.High.values, 'dL': D.Low.values,
           'dC': D.Close.values, 'dO': D.Open.values}
    for kk, v in S.items(): out['D_' + kk] = np.nan_to_num(v.astype(np.float64))
    np.savez(f'm_{p}O.npz', **out); print(p + 'O', len(D), {kk: int((v != 0).sum()) for kk, v in S.items()}, flush=True)
if __name__ == '__main__':
    for p in sys.argv[1:]: build(p)

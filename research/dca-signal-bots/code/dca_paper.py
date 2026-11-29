"""Paper ledger for the tradingagents signal-led DCA bots (Nov 29 2026 research, research/dca-signal-bots/).
Replays Yahoo 1-min futures bars (NQ=F for USTEC, ES=F for US500) from START through the same engine as the backtest.
Exness Standard swap-free costs, min lots. Run once a day after the US close (e.g. 21:30 UTC weekdays).
Writes ledger.json next to this file."""
import json, os, sys, urllib.request, numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from eng2 import run2
START = os.environ.get('DCA_START', '2026-11-30'); KILL = -300.0
BOTS = {
 'USTEC IBS DCA': dict(fut='NQ=F', cash='^NDX', sig='ibs', step=0.15, stepm=1.0, ne=3, lots=[0.05, 0.05, 0.05, 0.05], tp=0.2, stop=3.0, tptr=0.03, spread=1.12, slip=0.30),
 'US500 %R2 DCA': dict(fut='ES=F', cash='^GSPC', sig='wr2', step=0.25, stepm=1.0, ne=2, lots=[0.14, 0.28, 0.56], tp=0.3, stop=0.0, tptr=0.0, spread=0.40, slip=0.10),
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
def sessions(m1, m5):
    X = pd.concat([m5[m5.index < m1.index[0]], m1]).sort_index()
    ny = X.index.tz_localize('UTC').tz_convert('America/New_York'); mm = ny.hour * 60 + ny.minute
    Y = X[(mm >= 570) & (mm <= 955)].copy(); Y['d'] = ny[(mm >= 570) & (mm <= 955)].tz_localize(None).normalize()
    D = Y.groupby('d').agg(Open=('o', 'first'), High=('h', 'max'), Low=('l', 'min'), Close=('c', 'last'), last=('c', lambda s: s.index[-1]))
    return D[D.index.dayofweek < 5]
def bot(name, b):
    m1 = minutes(b['fut']); m5 = yahoo(b['fut'], '5m', '60d'); D = sessions(m1, m5)
    cash = yahoo(b['cash'], '1d', '2y'); s200 = cash.c.rolling(200).mean()
    up = (cash.c > s200).reindex(D.index, method='ffill').fillna(False).values; dn = (cash.c < s200).reindex(D.index, method='ffill').fillna(False).values
    o, h, l, c = D.Open, D.High, D.Low, D.Close
    if b['sig'] == 'ibs':
        x = ((c - l) / (h - l).replace(0, np.nan)).values; sig = np.where((x < 0.2) & up, 1, np.where((x > 0.8) & dn, -1, 0))
    else:
        wr = ((h.rolling(2).max() - c) / (h.rolling(2).max() - l.rolling(2).min()).replace(0, np.nan) * -100).values
        sig = np.where((wr < -90) & up, 1, np.where((wr > -10) & dn, -1, 0))
    tr = pd.concat([h - l, (h - c.shift()).abs(), (l - c.shift()).abs()], axis=1).max(axis=1).rolling(14).mean().fillna(0).values
    exL = (c > h.shift()).values; exS = (c < l.shift()).values; trend = np.where(up, 1.0, np.where(dn, -1.0, 0.0))
    M = m1[m1.index >= pd.Timestamp(START)]
    if len(M) == 0: return {'bot': name, 'note': 'no bars yet'}
    t = M.index.values.astype('datetime64[m]').astype(np.int64); dt = (pd.DatetimeIndex(D['last']) + pd.Timedelta(minutes=1)).values.astype('datetime64[m]').astype(np.int64)
    di = np.searchsorted(dt, t, side='right') - 1; ok = di >= 0; dic = np.clip(di, 0, None); since = np.where(ok, t - dt[dic], 10**9)
    s = np.where(ok, sig[dic], 0).astype(float); allow = ok & (since < 5); dec0 = ok & (since == 0)
    eL = dec0 & exL[dic]; eS = dec0 & exS[dic]; z = np.zeros(len(t), np.bool_)
    atr = np.where(ok, tr[dic], 0.0); ad = np.where(ok, trend[dic], 0.0)
    rec = np.zeros((5000, 4)); L = np.zeros(12); L[:len(b['lots'])] = b['lots']
    r = run2(M.o.values, M.h.values, M.l.values, M.c.values, s, allow, ad, eL, eS, atr, 0, len(t), b['step'], b['stepm'], L, b['ne'], b['tp'], b['stop'], 0,
             1.0, b['spread'], b['slip'], 3000.0, rec, 1, 0.0, 0.0, b['tptr'], z, z)
    bs = [dict(opened=str(M.index[int(x[0])]), closed=str(M.index[int(x[1])]), orders=int(x[3]), pnl=round(float(x[2]), 2)) for x in rec[:r[6]]]
    realized = sum(x['pnl'] for x in bs)
    last = D.iloc[-1]; today = int(sig[-1])
    return {'bot': name, 'baskets': bs, 'realized': round(realized, 2), 'open_basket': bool(r[5]), 'total_incl_open': round(float(r[0]), 2),
            'wins': int(sum(x['pnl'] > 0 for x in bs)), 'max_drop': round(float(r[1]), 2),
            'last_session': str(D.index[-1].date()), 'last_signal': {1: 'BUY basket at close', -1: 'SELL basket at close', 0: 'none'}[today],
            'atr14': round(float(tr[-1]), 1), 'data_to': str(m1.index[-1])}
if __name__ == '__main__':
    out = {'start': START, 'kill_combined': KILL, 'bots': [bot(n, b) for n, b in BOTS.items()]}
    tot = sum(x.get('total_incl_open', 0) for x in out['bots']); out['combined'] = round(tot, 2); out['killed'] = tot <= KILL
    json.dump(out, open(os.path.join(HERE, 'ledger.json'), 'w'), indent=1); print(json.dumps(out, indent=1)[:3000])

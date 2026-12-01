"""US500 failed value-high short, SHADOW paper (tradingagents, from 2026-12-01). Research: research/volume_profile/README.md.
Day D (New York cash session 9:30-16:00): today's time-at-price POC is ABOVE yesterday's value-area high, but the 16:00 close is
BELOW yesterday's value-area low (value built higher, then the auction failed). SHORT US500 0.14 lot at the 16:00 close.
Stop = close + 0.5 x ATR14, target = close - 0.5 x ATR14 (ATR14 = mean of last 14 cash-session ranges incl. day D).
Exit at stop/target during cash hours, else at the 5th following session's close. Costs 0.4 spread + 0.2 slip pts.
Backtest 2012-Nov 2026: 58 trades (~4/yr), 83% wins, avg hold 1 day; does NOT pass the multiple-testing check -> shadow only.
Prices: Yahoo ^GSPC 1-min (true UTC epoch, converted to America/New_York: DST-safe). Writes ledger.json here."""
import json, os, urllib.request, math, pandas as pd, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); START = pd.Timestamp('2026-12-01'); LOT = 0.14; COST = 0.6; KILL = -300.0
def yahoo(sym, interval, rng):
    u = f"https://query1.finance.yahoo.com/v8/finance/chart/{sym}?interval={interval}&range={rng}"
    r = json.load(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=60))["chart"]["result"][0]
    q = r["indicators"]["quote"][0]
    X = pd.DataFrame({'o': q['open'], 'h': q['high'], 'l': q['low'], 'c': q['close']}, index=pd.to_datetime(r['timestamp'], unit='s', utc=True).tz_convert('America/New_York')).dropna()
    return X
def tpo(h, l, b):
    lo = l.min(); i0 = math.floor(lo / b); n = math.floor(h.max() / b) - i0 + 1; cnt = np.zeros(n)
    for hh, ll in zip(h, l): cnt[math.floor(ll / b) - i0: math.floor(hh / b) - i0 + 1] += 1
    p = int(cnt.argmax()); s = cnt[p]; a = z = p; tot = cnt.sum()
    while s < 0.7 * tot:
        up = cnt[z + 1] if z + 1 < n else -1; dn = cnt[a - 1] if a > 0 else -1
        if up >= dn: z += 1; s += up
        else: a -= 1; s += dn
    return (i0 + p + 0.5) * b, (i0 + z + 1) * b, (i0 + a) * b
def path():
    p = os.path.join(HERE, 'ledger.json'); return json.load(open(p)) if os.path.exists(p) else dict(trades=[])
if __name__ == '__main__':
    M = yahoo('^GSPC', '1m', '7d'); M = M[(M.index.hour * 60 + M.index.minute >= 570) & (M.index.hour * 60 + M.index.minute < 960)]
    Dd = yahoo('^GSPC', '1d', '3mo'); rngs = (Dd.h - Dd.l); now = pd.Timestamp.now(tz='America/New_York')
    days = sorted(set(M.index.normalize())); L = path(); T = {t['signal_day']: t for t in L['trades']}
    b = float(M.c.iloc[-1]) * 0.0002
    for i in range(1, len(days)):
        d, pdy = days[i], days[i - 1]
        if d.tz_localize(None) < START or str(d.date()) in T: continue
        g = M[M.index.normalize() == d]; gp = M[M.index.normalize() == pdy]
        if len(g) < 380 or g.index[-1].hour * 60 + g.index[-1].minute < 959 or len(gp) < 300: continue   # need a complete session
        poc, vah, val = tpo(g.h.values, g.l.values, b); ppoc, pvah, pval = tpo(gp.h.values, gp.l.values, b)
        if poc > pvah and g.c.iloc[-1] < pval:
            atr = float(rngs[rngs.index.normalize() <= d.normalize()].tail(14).mean()); px = float(g.c.iloc[-1])
            T[str(d.date())] = dict(signal_day=str(d.date()), entry_ny=str(g.index[-1]), entry=px, stop=px + 0.5 * atr, target=px - 0.5 * atr, status='open')
    for t in T.values():
        if t['status'] != 'open': continue
        after = M[M.index > pd.Timestamp(t['entry_ny'])]; sess = sorted(set(after.index.normalize()))[:5]
        after = after[after.index.normalize().isin(sess)]
        for ts, r in after.iterrows():
            if r.o >= t['stop'] or r.h >= t['stop']: ex = max(r.o, t['stop']); t.update(status='closed', exit=ex, exit_ny=str(ts), result='stop'); break
            if r.o <= t['target'] or r.l <= t['target']: ex = min(r.o, t['target']) if r.o <= t['target'] else t['target']; t.update(status='closed', exit=ex, exit_ny=str(ts), result='target'); break
        if t['status'] == 'open' and len(sess) == 5 and after.index[-1].hour * 60 + after.index[-1].minute >= 959:
            t.update(status='closed', exit=float(after.c.iloc[-1]), exit_ny=str(after.index[-1]), result='time')
        if t['status'] == 'closed': t['pnl'] = round((t['entry'] - t['exit'] - COST) * LOT, 2)
        else: t['pnl_open'] = round((t['entry'] - float(M.c.iloc[-1]) - COST) * LOT, 2)
    rows = sorted(T.values(), key=lambda x: x['signal_day']); tot = round(sum(r.get('pnl', 0) + r.get('pnl_open', 0) for r in rows), 2)
    out = dict(name='US500 failed value-high short (0.14 lot) - SHADOW', status='Shadow (no real orders)', start=str(START.date()),
               updated_utc=pd.Timestamp.now(tz='UTC').strftime('%Y-%m-%d %H:%M'), total_usd=tot, kill=KILL, trades=rows)
    json.dump(out, open(os.path.join(HERE, 'ledger.json'), 'w'), indent=1); print(json.dumps(out, indent=1))

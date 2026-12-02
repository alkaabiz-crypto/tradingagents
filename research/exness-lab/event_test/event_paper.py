"""Pre-FOMC USTEC buy, paper (tradingagents, from 2026-12-01). Research: research/event_test/README.md.
Rule: BUY USTEC 0.05 lot at 15:55 New York two calendar days before a scheduled FOMC decision (Monday before a Wednesday decision);
SELL 1 hour after the 14:00 NY decision (15:00 NY on decision day). Costs: Exness spread 1.12 pt + 0.3 slip each side. Kill -$300.
Prices: Yahoo NQ=F 5-min bars (true UTC). All times handled in America/New_York (DST-safe). Writes ledger.json here."""
import json, os, urllib.request, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); START = pd.Timestamp('2026-12-01'); LOT = 0.05; KILL = -300.0
FOMC = ['2026-12-09']  # add the 2027 dates from federalreserve.gov/monetarypolicy/fomccalendars.htm (not reachable from the cloud); unscheduled meetings never count
def ny(d, hm): return pd.Timestamp(f'{d} {hm}', tz='America/New_York')
def trades():
    for d in FOMC:
        dec = ny(d, '14:00'); ent = (dec - pd.Timedelta(days=2)).normalize().tz_localize(None); ent = ny(str(ent.date()), '15:55')
        yield d, ent, dec + pd.Timedelta(hours=1)
def bars():
    u = "https://query1.finance.yahoo.com/v8/finance/chart/NQ=F?interval=5m&range=60d"
    r = json.load(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=60))["chart"]["result"][0]
    q = r["indicators"]["quote"][0]; return pd.Series(q["open"], index=pd.to_datetime(r["timestamp"], unit="s", utc=True)).dropna()
def at(B, t):
    k = B[B.index >= t.tz_convert('UTC')]; return (float(k.iloc[0]), str(k.index[0])) if len(k) and (k.index[0] - t.tz_convert('UTC')) <= pd.Timedelta(minutes=30) else (None, None)
if __name__ == '__main__':
    B = bars(); now = pd.Timestamp.now(tz='America/New_York'); rows = []; nxt = None
    for d, ent, ex in trades():
        if ent.tz_localize(None) < START: continue
        if now < ent:
            nxt = nxt or dict(fomc=d, buy_at_ny=str(ent), sell_at_ny=str(ex)); continue
        pe, te = at(B, ent); row = dict(fomc=d, entry_ny=str(ent), entry=pe)
        if now >= ex:
            px_, tx = at(B, ex); row.update(exit_ny=str(ex), exit=px_, status='closed')
            if pe and px_: row['pnl'] = round((px_ - pe - 1.12 - 0.6) * LOT, 2)
        else:
            row.update(status='open', last=float(B.iloc[-1]), pnl_open=round((float(B.iloc[-1]) - pe - 1.12 - 0.6) * LOT, 2) if pe else None)
        rows.append(row)
    tot = round(sum(r.get('pnl', 0) or 0 for r in rows) + sum(r.get('pnl_open', 0) or 0 for r in rows), 2)
    out = dict(name='Pre-FOMC USTEC buy (0.05 lot)', start=str(START.date()), updated_utc=pd.Timestamp.now(tz='UTC').strftime('%Y-%m-%d %H:%M'),
               total_usd=tot, kill=KILL, status='STOP' if tot <= KILL else 'trading allowed', next_trade=nxt, trades=rows)
    json.dump(out, open(os.path.join(HERE, 'ledger.json'), 'w'), indent=1); print(json.dumps(out, indent=1))

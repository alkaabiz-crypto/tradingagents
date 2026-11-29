"""Daily paper ledger for the 3 daily traders (frozen 2026-11-27, Batch 29/29b).
T1 BTC Williams both sides (0.01 lot): buy-stop = today's UTC open + 0.5 x yesterday's range, sell-stop = open - 0.5 x range,
   the other level is the stop, close at 23:59 UTC. Both hit = loss of the full distance. Cost $3.20/side + 2 bp.
T2 ETH Williams both sides (assumed 0.1 ETH): same rule; cost 5 bp round trip + 2 bp.
T3 Cross-market strength rotation ($1,000+ account): at the US close, hold the one of USTEC(QQQ), US500(SPY), US30(DIA), BTC with
   the best 63-day return among those above their 200-day; hold to the next US close; P&L = % move x min-lot exposure
   (USTEC $1,300, US500 $1,000, US30 $1,000, BTC $584), cost charged on switches.
Prints JSON rows from START (UTC / US dates); today's row shows the orders."""
import json, sys, time, urllib.request, os, numpy as np, pandas as pd
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))) if _os.path.basename(_os.path.dirname(_os.path.abspath(__file__))) != 'tradingagents-lab' else _os.path.dirname(_os.path.abspath(__file__))); import cryptofeed  # AUDIT FIX Nov 29 2026: crypto bars from Binance (see cryptofeed.py)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from yahoo_daily import crypto_daily
START = sys.argv[1] if len(sys.argv) > 1 else "2026-11-27"
def get(s, rng="2y"):
    u = f"https://query1.finance.yahoo.com/v8/finance/chart/{s}?interval=1d&range={rng}"
    r = cryptofeed.chart(u)["chart"]["result"][0]; q = r["indicators"]["quote"][0]
    d = pd.DataFrame({k: q[k] for k in ("open", "high", "low", "close")}, index=pd.to_datetime(r["timestamp"], unit="s", utc=True).date).dropna()
    return d[~d.index.duplicated(keep="last")]
today = pd.Timestamp.now("UTC").date(); rows = []
for name, sym, units, cost in (("T1 BTC Williams", "BTC-USD", 0.01, None), ("T2 ETH Williams", "ETH-USD", 0.1, 7e-4)):
    d = crypto_daily(sym, "3mo"); live = d.loc[[today]] if today in d.index else None; d = d[d.index < today]
    for i in range(1, len(d) + 1):
        day = d.index[i] if i < len(d) else today
        if str(day) < START: continue
        R = d.iloc[i - 1].high - d.iloc[i - 1].low
        o = d.iloc[i].open if i < len(d) else (live.iloc[0].open if live is not None else np.nan)
        U, D = o + 0.5 * R, o - 0.5 * R; row = dict(strategy=name, day=str(day), buy_stop=round(U, 2), sell_stop=round(D, 2), filled="", entry=None, exit=None, pnl=None)
        if i < len(d):
            t = d.iloc[i]; up, dn = t.high >= U, t.low <= D; c = (6.4 * units if cost is None else cost * t.open * units)
            if up and dn: row.update(filled="both (worst case)", entry=round(U, 2), exit=round(D, 2), pnl=round(-units * (U - D) - c - 2e-4 * units * U, 2))
            elif up: e = max(U, t.open); row.update(filled="long", entry=round(e, 2), exit=round(t.close, 2), pnl=round(units * (t.close - e) - c - 2e-4 * units * e, 2))
            elif dn: e = min(D, t.open); row.update(filled="short", entry=round(e, 2), exit=round(t.close, 2), pnl=round(units * (e - t.close) - c - 2e-4 * units * e, 2))
            else: row.update(filled="no fill", pnl=0.0)
        else: row["filled"] = "orders for today"
        rows.append(row)
EXP = {"QQQ": 1300, "SPY": 1000, "DIA": 1000, "BTC-USD": 584}; BP = {"QQQ": 1.4, "SPY": 1.6, "DIA": 1.3, "BTC-USD": 3}; NAME = {"QQQ": "USTEC", "SPY": "US500", "DIA": "US30", "BTC-USD": "BTCUSD"}
C = pd.DataFrame({k: get(k)["close"] for k in EXP}).sort_index(); us = C["QQQ"].notna(); C = C.ffill()[us]
above = C > C.rolling(200).mean(); sc = C.pct_change(63).where(above)
pick = sc.apply(lambda r: r.idxmax() if r.notna().any() else None, axis=1); pick = pick.where(pick.notna(), None); held = pick.shift().where(pick.shift().notna(), None)
for i, day in enumerate(C.index):
    if str(day) < START: continue
    h = held.iloc[i]; prev = held.iloc[i - 1]; h = h if isinstance(h, str) else None
    pnl = 0.0 if h is None else round((C[h].iloc[i] / C[h].iloc[i - 1] - 1 - (BP[h] / 1e4 if h != prev else 0)) * EXP[h], 2)
    rows.append(dict(strategy="T3 rotation", day=str(day), filled=f"held {NAME[h]}" if h else "flat", pnl=pnl, next=(NAME.get(pick.iloc[i]) if isinstance(pick.iloc[i], str) else "flat")))
print(json.dumps(rows))

"""UTC daily bars for crypto rebuilt from Yahoo hourly bars (Yahoo's daily crypto series sometimes skips a day)."""
import json, urllib.request, pandas as pd
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))) if _os.path.basename(_os.path.dirname(_os.path.abspath(__file__))) != 'tradingagents-lab' else _os.path.dirname(_os.path.abspath(__file__))); import cryptofeed  # AUDIT FIX Nov 29 2026: crypto bars from Binance (see cryptofeed.py)
def crypto_daily(sym, rng="3mo"):
    u = f"https://query1.finance.yahoo.com/v8/finance/chart/{sym}?interval=1h&range={rng}"
    r = cryptofeed.chart(u)["chart"]["result"][0]; q = r["indicators"]["quote"][0]
    h = pd.DataFrame({k: q[k] for k in ("open", "high", "low", "close")}, index=pd.to_datetime(r["timestamp"], unit="s", utc=True)).dropna()
    d = h.groupby(h.index.date).agg(open=("open", "first"), high=("high", "max"), low=("low", "min"), close=("close", "last"), n=("close", "size"))
    return d

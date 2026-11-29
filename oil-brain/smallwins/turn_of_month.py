"""Turn of the month (pre-registered 2026-11-29, before any run; new academic idea, small regular trades).
Academic: US stock returns cluster in the last trading day of a month and the first 3 of the next (Ariel 1987;
Lakonishok & Smidt 1988; McConnell & Xu 2008 RFS "Equity returns at the turn of the month": the whole equity premium
1926-2005 came in those 4 days, in 30 of 35 countries). Proposed cause: month-end pay / pension flows. Not yet known
whether it survives since 2014 on CFD costs, or whether it shows in oil and gold.
The user's Exness account is swap-free (ACCOUNT.md), so a 4-day hold pays only one spread.
Markets (8): SPY, QQQ, IWM, DIA (US indexes), USO, XLE (oil), GLD (gold), BTC-USD (crypto, NYSE calendar used).
Windows (long only), entry at the CLOSE before the window, exit at the close of its last day:
  W1 TOM: last trading day of the month + first 3 of the next (days -1..+3; enter at the close of day -2)
  W2 last day only (-1)
  W3 first 3 days only (+1..+3)
  3 x 8 = 24 systems; luck bar Sidak 1% for 24.  One trade a month per system (~12 a year).
Costs: costs.round_trip(symbol) per trade (Exness Standard spread, no commission, no swap). Adjusted closes.
Periods by entry: IS < 2014, OOS 2014-2019, HOLDOUT 2020+.
PASS (fixed): mean net > 0 in OOS AND HOLDOUT; > 0 at 2x cost post-2014; post-2014 t >= Sidak bar; random-window
placebo (same number of trades post-2014, random entry days not in the window, same hold length, 2000 runs, seed 129)
p <= 0.01; neighbours (W1 as -2..+3 and -1..+2; W3 as +1..+2 and +1..+4; W2 as -2..-1) >= 70% pass the basic gates.
Deflated Sharpe reported (E6). A pass here is mostly market exposure timed to 4 days, which is fine for the user.
Research, not financial advice.      python3 oil-brain/smallwins/turn_of_month.py
"""
import os, sys, math
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__)); OB = os.path.dirname(HERE)
sys.path.insert(0, OB)
import costs

MARKETS = ["SPY", "QQQ", "IWM", "DIA", "USO", "XLE", "GLD", "BTC-USD"]
WINDOWS = {"W1 TOM -1..+3": (-1, 3), "W2 last day": (-1, -1), "W3 first 3": (1, 3)}
NEIGH = {"W1 TOM -1..+3": [(-2, 3), (-1, 2)], "W2 last day": [(-2, -1)], "W3 first 3": [(1, 2), (1, 4)]}


def sidak_t(m, alpha=0.01):
    p = 1 - (1 - alpha) ** (1 / m); lo, hi = 0.0, 10.0
    for _ in range(60):
        mid = (lo + hi) / 2; lo, hi = (mid, hi) if math.erfc(mid / math.sqrt(2)) > p else (lo, mid)
    return hi


def tstat(x):
    x = np.asarray(x); return x.mean() / (x.std(ddof=1) / np.sqrt(len(x))) if len(x) > 2 else np.nan


def closes(sym, cal=None):
    import yfinance as yf
    c = yf.Ticker(sym).history(period="max", auto_adjust=True).Close.dropna()
    c.index = c.index.tz_localize(None).normalize(); c = c[~c.index.duplicated()]
    c = c[c.index < pd.Timestamp.now().normalize()]
    if cal is not None:                                    # crypto on the NYSE calendar
        c = c.reindex(cal).ffill().dropna()
    return c


def day_numbers(idx):
    """-1 = last trading day of the month, -2 = the one before; +1 = first trading day, ..."""
    s = pd.Series(range(len(idx)), index=idx); m = idx.to_period("M")
    pos = s.groupby(m).cumcount() + 1; neg = -(s.groupby(m).cumcount(ascending=False) + 1)
    return pos.values, neg.values


def trades(c, a, b):
    """Entry at the close before day a, exit at the close of day b. Returns a Series indexed by entry date."""
    pos, neg = day_numbers(c.index); v = c.values; out, idx = [], []
    # start position of each window
    if a < 0:
        starts = np.where(neg == a)[0]
    else:
        starts = np.where(pos == a)[0]
    for s in starts:
        e = s + (b - a)
        if s - 1 < 0 or e >= len(v): continue
        out.append(v[e] / v[s - 1] - 1); idx.append(c.index[s - 1])
    return pd.Series(out, index=pd.DatetimeIndex(idx), dtype=float), (b - a + 1)


def evaluate(c, a, b, cost):
    g, hold = trades(c, a, b); r = g - cost; post = r[r.index >= "2014-01-01"]
    seg = lambda lo, hi: r[(r.index >= lo) & (r.index < hi)].mean() * 1e4
    row = dict(n_post=len(post), IS_bp=seg("1900", "2014-01-01"), OOS_bp=seg("2014-01-01", "2020-01-01"),
               HO_bp=seg("2020-01-01", "2100"), post_bp=post.mean() * 1e4, post2x_bp=(post.mean() - cost) * 1e4,
               t=tstat(post), win=float((post > 0).mean()))
    row["basic"] = bool(row["OOS_bp"] > 0 and row["HO_bp"] > 0 and row["post2x_bp"] > 0)
    return row, post, hold


def main():
    N = len(MARKETS) * len(WINDOWS); bar = sidak_t(N); rng = np.random.default_rng(129); rows = []
    cal = closes("SPY").index
    print(f"{N} systems, luck bar t >= {bar:.2f}")
    for sym in MARKETS:
        c = closes(sym, cal if sym.endswith("-USD") else None); cost = costs.round_trip(sym)
        for name, (a, b) in WINDOWS.items():
            row, post, hold = evaluate(c, a, b, cost)
            row.update(sym=sym, window=name, cost_bp=cost * 1e4, placebo_p=np.nan, neighbours=np.nan)
            if row["basic"] and row["t"] >= bar:
                cp = c[c.index >= "2014-01-01"]; v = cp.values
                pos, neg = day_numbers(cp.index)
                if a < 0:
                    inwin = ((neg >= a) & (neg <= min(b, -1))) | ((pos >= 1) & (pos <= b))
                else:
                    inwin = (pos >= a) & (pos <= b)
                ok = [i for i in range(len(v) - hold) if not inwin[i + 1:i + 1 + hold].any()]
                sims = [np.mean([v[i + hold] / v[i] - 1 for i in rng.choice(ok, size=len(post), replace=False)]) - cost
                        for _ in range(2000)]
                row["placebo_p"] = float((np.array(sims) >= post.mean()).mean())
                row["neighbours"] = float(np.mean([evaluate(c, x, y, cost)[0]["basic"] for x, y in NEIGH[name]]))
            rows.append(row)
    df = pd.DataFrame(rows)
    df["PASS"] = df.basic & (df.t >= bar) & (df.placebo_p <= 0.01) & (df.neighbours >= 0.7)
    df.to_csv(os.path.join(HERE, "turn_of_month_results.csv"), index=False)
    pd.set_option("display.width", 220)
    print(df.sort_values("t", ascending=False)[["sym", "window", "n_post", "cost_bp", "IS_bp", "OOS_bp", "HO_bp", "post_bp",
          "post2x_bp", "t", "win", "basic", "placebo_p", "neighbours", "PASS"]].round(2).to_string(index=False))
    print("\nPASS:", df[df.PASS][["sym", "window"]].values.tolist() or "none")


if __name__ == "__main__":
    main()

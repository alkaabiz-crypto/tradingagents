"""Narrow-range (NR4 / NR7) breakout, oil first (pre-registered 2026-12-06, before any run; trader lore + volatility
clustering; small same-day trades).
LORE / practitioner: Crabel 1990 "Day Trading with Short Term Price Patterns and Opening Range Breakout": after the
narrowest range of the last 4 (NR4) or 7 (NR7) days, price tends to break out and run. ACADEMIC backing is only
indirect (volatility compression -> expansion; range-based volatility, Parkinson 1980). Listed as untested in
candles/REF_evidence.md row 15. Unknown whether the breakout DIRECTION pays after CFD spread.
Markets (Yahoo daily OHLC, auto-adjusted): USO, XLE, GLD, SLV, SPY, QQQ, IWM (gap_fade.ohlc).
Signal day s: range(s) = High - Low is the smallest of the last N days (N = 4 or 7, ties count).
Next day t, stop orders at yesterday's high H and low L, exit at t's close (no swap):
  LONG breakout: if High(t) > H, buy at max(Open(t), H); protective stop at L.
  SHORT breakdown: if Low(t) < L, sell at min(Open(t), L); protective stop at H.
  Daily bars cannot show which came first: if the same day also breaks the other side, the trade is counted as
  STOPPED (worst case). Long and short are separate systems.
  7 markets x 2 patterns (NR4, NR7) x 2 sides = 28 systems; luck bar Sidak 1% for 28.
Costs: costs.round_trip(market) per trade (Exness Standard spread; swap-free).
Periods by trade date: IS < 2014, OOS 2014-2019, HOLDOUT 2020+.
PASS (fixed): mean net > 0 in OOS AND HOLDOUT; > 0 at 2x cost post-2014; post-2014 t >= Sidak bar; placebo (the same
breakout trade taken after random NON-narrow days, same count post-2014, 2000 runs, seed 137) p <= 0.01;
neighbours (NR3 & NR5 for NR4; NR6 & NR8 for NR7) >= 70% pass the basic gates (i.e. both). Deflated Sharpe noted (E6).
Research, not financial advice.      python3 oil-brain/smallwins/nr_breakout.py
"""
import os, sys
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__)); OB = os.path.dirname(HERE)
sys.path.insert(0, OB); sys.path.insert(0, HERE)
import costs
from turn_of_month import sidak_t, tstat
from gap_fade import MARKETS, ohlc

PATTERNS = {4: (3, 5), 7: (6, 8)}
SIDES = {"long breakout": 1, "short breakdown": -1}


def trades(d, side):
    """return of the breakout trade on every day t (NaN if not triggered), using yesterday's H/L."""
    H, L = d.High.shift(1), d.Low.shift(1)
    if side > 0:
        hit = d.High > H; entry = np.maximum(d.Open, H); stopped = d.Low < L
        r = np.where(stopped, L / entry - 1, d.Close / entry - 1)
    else:
        hit = d.Low < L; entry = np.minimum(d.Open, L); stopped = d.High > H
        r = np.where(stopped, 1 - H / entry, 1 - d.Close / entry)
    return pd.Series(np.where(hit, r, np.nan), index=d.index)


def narrow(d, n):
    rng = d.High - d.Low
    return (rng <= rng.rolling(n).min()).shift(1).fillna(False).astype(bool)   # signal was yesterday


def evaluate(tr, flag, cost):
    r = tr[flag].dropna() - cost; post = r[r.index >= "2014-01-01"]
    seg = lambda lo, hi: r[(r.index >= lo) & (r.index < hi)].mean() * 1e4
    row = dict(n_post=len(post), per_year=len(post) / 12.9, IS_bp=seg("1900", "2014-01-01"),
               OOS_bp=seg("2014-01-01", "2020-01-01"), HO_bp=seg("2020-01-01", "2100"), post_bp=post.mean() * 1e4,
               post2x_bp=(post.mean() - cost) * 1e4, t=tstat(post), win=float((post > 0).mean()),
               worst_pct=post.min() * 100 if len(post) else np.nan)
    row["basic"] = bool(row["OOS_bp"] > 0 and row["HO_bp"] > 0 and row["post2x_bp"] > 0)
    return row, post


def main():
    N = len(MARKETS) * len(PATTERNS) * len(SIDES); bar = sidak_t(N); rng = np.random.default_rng(137); rows = []
    print(f"{N} systems, luck bar t >= {bar:.2f}")
    for m in MARKETS:
        d = ohlc(m); cost = costs.round_trip(m)
        for name, side in SIDES.items():
            tr = trades(d, side)
            for n, nb in PATTERNS.items():
                flag = narrow(d, n)
                row, post = evaluate(tr, flag, cost)
                row.update(market=m, pattern=f"NR{n}", rule=name, cost_bp=cost * 1e4, placebo_p=np.nan, neighbours=np.nan)
                if row["basic"] and row["t"] >= bar and len(post) > 10:
                    pool = (tr[~flag].dropna()); pool = pool[pool.index >= "2014-01-01"].values
                    sims = [rng.choice(pool, size=len(post), replace=False).mean() - cost for _ in range(2000)]
                    row["placebo_p"] = float((np.array(sims) >= post.mean()).mean())
                    row["neighbours"] = float(np.mean([evaluate(tr, narrow(d, k), cost)[0]["basic"] for k in nb]))
                rows.append(row)
    out = pd.DataFrame(rows)
    out["PASS"] = out.basic & (out.t >= bar) & (out.placebo_p <= 0.01) & (out.neighbours >= 0.7)
    out.to_csv(os.path.join(HERE, "nr_breakout_results.csv"), index=False)
    pd.set_option("display.width", 220)
    print(out[["market", "pattern", "rule", "n_post", "per_year", "cost_bp", "IS_bp", "OOS_bp", "HO_bp", "post_bp",
               "post2x_bp", "t", "win", "worst_pct", "basic", "placebo_p", "neighbours", "PASS"]].round(2).to_string(index=False))
    print("\nPASS:", out[out.PASS][["market", "pattern", "rule"]].values.tolist() or "none")


if __name__ == "__main__":
    main()

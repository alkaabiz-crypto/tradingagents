"""Extreme-week reversal, oil first (pre-registered 2026-12-17, before any run; academic idea, 1-week trades).
Academic: Lehmann 1990 (QJE) "Fads, martingales and market efficiency" and Lo & MacKinlay 1990: last week's losers beat
last week's winners the next week (short-term reversal; liquidity provision). LORE: "after a big week, expect a pause".
Signal at the Friday close (weekly bars = last trading day of each week): this week's close->close return is in
  (D) the bottom 10% or (U) the top 10% of the previous 52 weekly returns (known at the close).
Trade: enter at that Friday close, hold 1 week, exit at next week's last close. Weekly signals cannot overlap.
  Direction from in-sample only (< 2014: long if IS mean > 0, else short), then frozen.
Markets (Yahoo daily, auto-adjusted): USO, XLE, GLD, SLV, SPY, QQQ, IWM.  7 markets x 2 = 14 systems; Sidak 1% bar for 14.
Costs: costs.round_trip(market) per trade (Exness Standard spread; swap-free).
Periods by entry date: IS < 2014, OOS 2014-2019, HOLDOUT 2020+. Systems with < 20 post-2014 trades: reported, not judged.
PASS (fixed): mean net > 0 in OOS AND HOLDOUT; > 0 at 2x cost post-2014; post-2014 t >= Sidak bar; random-entry placebo
(same count post-2014 from all weekly returns, same side, 2000 runs, seed 146) p <= 0.01;
neighbour check -> the 20% threshold must pass "basic".
Deflated Sharpe noted (E6). Research, not financial advice.      python3 oil-brain/smallwins/weekly_reversal.py
"""
import os, sys
import numpy as np, pandas as pd, yfinance as yf

HERE = os.path.dirname(os.path.abspath(__file__)); OB = os.path.dirname(HERE)
sys.path.insert(0, OB); sys.path.insert(0, HERE)
import costs
from turn_of_month import sidak_t
from jobs_day import evaluate

MARKETS = ["USO", "XLE", "GLD", "SLV", "SPY", "QQQ", "IWM"]


def weekly(sym):
    c = yf.Ticker(sym).history(period="max", auto_adjust=True).Close.dropna()
    c.index = pd.DatetimeIndex(c.index.date)
    w = c.groupby(c.index.to_period("W-FRI")).last(); w.index = c.groupby(c.index.to_period("W-FRI")).apply(lambda s: s.index[-1])
    return w


def trades(w, q, kind):
    r = w.pct_change(); nxt = r.shift(-1)
    lo = r.shift(1).rolling(52).quantile(q); hi = r.shift(1).rolling(52).quantile(1 - q)
    sig = (r < lo) if kind == "D" else (r > hi)
    return nxt[sig].dropna(), nxt.dropna()


def main():
    N = len(MARKETS) * 2; bar = sidak_t(N); rng = np.random.default_rng(146); rows = []
    print(f"{N} systems, luck bar t >= {bar:.2f}  (extreme week = 10% tail of last 52 weeks, hold 1 week)")
    for m in MARKETS:
        w = weekly(m); cost = costs.round_trip(m)
        for k in ("D", "U"):
            r, allr = trades(w, 0.10, k); side = 1 if r[r.index < "2014-01-01"].mean() > 0 else -1
            row, post = evaluate(r, side, cost)
            row.update(market=m, sys=k, side="long" if side > 0 else "short", cost_bp=cost * 1e4,
                       placebo_p=np.nan, neighbours=np.nan)
            if row["n_post"] < 20: row["basic"] = False
            if row["basic"] and row["t"] >= bar:
                pool = allr[allr.index >= "2014-01-01"].values
                sims = [side * rng.choice(pool, size=len(post), replace=False).mean() - cost for _ in range(2000)]
                row["placebo_p"] = float((np.array(sims) >= post.mean()).mean())
                row["neighbours"] = float(evaluate(trades(w, 0.20, k)[0], side, cost)[0]["basic"])
            rows.append(row)
    out = pd.DataFrame(rows)
    out["PASS"] = out.basic & (out.t >= bar) & (out.placebo_p <= 0.01) & (out.neighbours >= 0.7)
    out.to_csv(os.path.join(HERE, "weekly_reversal_results.csv"), index=False)
    pd.set_option("display.width", 230)
    print(out[["market", "sys", "side", "n_post", "cost_bp", "IS_bp", "OOS_bp", "HO_bp", "post_bp", "post2x_bp", "t",
               "win", "worst_pct", "basic", "placebo_p", "neighbours", "PASS"]].round(2).to_string(index=False))
    print("\nPASS:", out[out.PASS][["market", "sys", "side"]].values.tolist() or "none")


if __name__ == "__main__":
    main()

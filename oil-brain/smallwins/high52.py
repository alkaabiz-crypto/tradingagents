"""52-week high / low, oil first (pre-registered 2026-12-14, before any run; academic idea, 5-day trades).
Academic: George & Hwang 2004 (Journal of Finance) "The 52-week high and momentum investing": prices near their 52-week
high keep rising (investors anchor on the high and under-react to news that pushes past it). LORE: "new highs make
new highs"; the opposite (new 52-week LOW) is the classic falling knife.
Signal at the close: (H) close is a new 252-trading-day closing high; (L) close is a new 252-day closing low.
Trade: enter at that close, hold 5 trading days, exit at the close; one position at a time (signals during a trade are
  ignored). Direction from in-sample only (< 2014: long if IS mean > 0, else short), then frozen.
Markets (Yahoo daily, auto-adjusted): USO, XLE, GLD, SLV, SPY, QQQ, IWM (gap_fade.MARKETS).
  7 markets x 2 = 14 systems; luck bar Sidak 1% for 14.
Costs: costs.round_trip(market) per trade (Exness Standard spread; swap-free).
Periods by entry date: IS < 2014, OOS 2014-2019, HOLDOUT 2020+. Systems with < 20 post-2014 trades are reported, not judged.
PASS (fixed): mean net > 0 in OOS AND HOLDOUT; > 0 at 2x cost post-2014; post-2014 t >= Sidak bar; random-entry placebo
(same count post-2014 drawn from all 5-day close->close windows, same side, 2000 runs, seed 143) p <= 0.01;
neighbour check -> the 126-day (6-month) high/low with the same hold must pass "basic".
Deflated Sharpe noted (E6). Research, not financial advice.      python3 oil-brain/smallwins/high52.py
"""
import os, sys
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__)); OB = os.path.dirname(HERE)
sys.path.insert(0, OB); sys.path.insert(0, HERE)
import costs
from turn_of_month import sidak_t
from gap_fade import MARKETS, ohlc
from jobs_day import evaluate

HOLD = 5


def trades(c, look, kind):
    roll = c.rolling(look).max() if kind == "H" else c.rolling(look).min()
    sig = (c >= roll) if kind == "H" else (c <= roll)
    sig &= c.rolling(look).count() == look
    v = c.values; out = {}; i = 0; s = sig.values
    while i < len(c) - HOLD:
        if s[i]:
            out[c.index[i]] = v[i + HOLD] / v[i] - 1; i += HOLD
        else:
            i += 1
    return pd.Series(out, dtype=float)


def main():
    N = len(MARKETS) * 2; bar = sidak_t(N); rng = np.random.default_rng(143); rows = []
    print(f"{N} systems, luck bar t >= {bar:.2f}  (new 252-day high / low, hold {HOLD} days)")
    for m in MARKETS:
        d = ohlc(m); cost = costs.round_trip(m); c = d.Close.dropna()
        for k in ("H", "L"):
            r = trades(c, 252, k); side = 1 if r[r.index < "2014-01-01"].mean() > 0 else -1
            row, post = evaluate(r, side, cost)
            row.update(market=m, sys=k, side="long" if side > 0 else "short", cost_bp=cost * 1e4,
                       placebo_p=np.nan, neighbours=np.nan)
            if row["n_post"] < 20: row["basic"] = False
            if row["basic"] and row["t"] >= bar:
                allw = (c.shift(-HOLD) / c - 1).dropna(); allw = allw[allw.index >= "2014-01-01"].values
                sims = [side * rng.choice(allw, size=len(post), replace=False).mean() - cost for _ in range(2000)]
                row["placebo_p"] = float((np.array(sims) >= post.mean()).mean())
                row["neighbours"] = float(evaluate(trades(c, 126, k), side, cost)[0]["basic"])
            rows.append(row)
    out = pd.DataFrame(rows)
    out["PASS"] = out.basic & (out.t >= bar) & (out.placebo_p <= 0.01) & (out.neighbours >= 0.7)
    out.to_csv(os.path.join(HERE, "high52_results.csv"), index=False)
    pd.set_option("display.width", 230)
    print(out[["market", "sys", "side", "n_post", "cost_bp", "IS_bp", "OOS_bp", "HO_bp", "post_bp", "post2x_bp", "t",
               "win", "worst_pct", "basic", "placebo_p", "neighbours", "PASS"]].round(2).to_string(index=False))
    print("\nPASS:", out[out.PASS][["market", "sys", "side"]].values.tolist() or "none")


if __name__ == "__main__":
    main()

"""High-volume days, oil first (pre-registered 2026-12-16, before any run; academic idea, 5-day trades).
Academic: Gervais, Kaniel & Mingelgrin 2001 (Journal of Finance) "The high-volume return premium": stocks with unusually
HIGH trading volume over a day/week tend to rise over the following weeks (attention / visibility). LORE: "volume
confirms the move" (follow) vs "climax volume marks the turn" (fade).
Signal at the close: today's volume > 2.0 x its 20-day average (known at the close), split by the day's direction:
  (U) the spike day closed up, (D) the spike day closed down.
Trade: enter at that close, hold 5 trading days, exit at the close; one position at a time.
  Direction from in-sample only (< 2014: long if IS mean > 0, else short), then frozen.
Markets (Yahoo daily, auto-adjusted, with volume): USO, XLE, GLD, SLV, SPY, QQQ, IWM.
  7 markets x 2 = 14 systems; luck bar Sidak 1% for 14.
Costs: costs.round_trip(market) per trade (Exness Standard spread; swap-free).
Periods by entry date: IS < 2014, OOS 2014-2019, HOLDOUT 2020+. Systems with < 20 post-2014 trades: reported, not judged.
PASS (fixed): mean net > 0 in OOS AND HOLDOUT; > 0 at 2x cost post-2014; post-2014 t >= Sidak bar; random-entry placebo
(same count post-2014 from all 5-day close->close windows, same side, 2000 runs, seed 145) p <= 0.01;
neighbour check -> the 1.5x volume threshold must pass "basic".
Deflated Sharpe noted (E6). Research, not financial advice.      python3 oil-brain/smallwins/volume_spike.py
"""
import os, sys
import numpy as np, pandas as pd, yfinance as yf

HERE = os.path.dirname(os.path.abspath(__file__)); OB = os.path.dirname(HERE)
sys.path.insert(0, OB); sys.path.insert(0, HERE)
import costs
from turn_of_month import sidak_t
from jobs_day import evaluate

MARKETS = ["USO", "XLE", "GLD", "SLV", "SPY", "QQQ", "IWM"]; HOLD = 5


def load(sym):
    d = yf.Ticker(sym).history(period="max", auto_adjust=True)[["Close", "Volume"]].dropna()
    d.index = pd.DatetimeIndex(d.index.date); return d[d.Volume > 0]


def trades(d, mult, kind):
    c = d.Close; ret = c.pct_change(); avg = d.Volume.rolling(20).mean().shift(1)
    sig = (d.Volume > mult * avg) & ((ret > 0) if kind == "U" else (ret < 0))
    v = c.values; s = sig.values; out = {}; i = 0
    while i < len(c) - HOLD:
        if s[i]: out[c.index[i]] = v[i + HOLD] / v[i] - 1; i += HOLD
        else: i += 1
    return pd.Series(out, dtype=float)


def main():
    N = len(MARKETS) * 2; bar = sidak_t(N); rng = np.random.default_rng(145); rows = []
    print(f"{N} systems, luck bar t >= {bar:.2f}  (volume > 2x 20-day avg, hold {HOLD} days)")
    for m in MARKETS:
        d = load(m); cost = costs.round_trip(m); c = d.Close
        for k in ("U", "D"):
            r = trades(d, 2.0, k); side = 1 if r[r.index < "2014-01-01"].mean() > 0 else -1
            row, post = evaluate(r, side, cost)
            row.update(market=m, sys=k, side="long" if side > 0 else "short", cost_bp=cost * 1e4,
                       placebo_p=np.nan, neighbours=np.nan)
            if row["n_post"] < 20: row["basic"] = False
            if row["basic"] and row["t"] >= bar:
                allw = (c.shift(-HOLD) / c - 1).dropna(); allw = allw[allw.index >= "2014-01-01"].values
                sims = [side * rng.choice(allw, size=len(post), replace=False).mean() - cost for _ in range(2000)]
                row["placebo_p"] = float((np.array(sims) >= post.mean()).mean())
                row["neighbours"] = float(evaluate(trades(d, 1.5, k), side, cost)[0]["basic"])
            rows.append(row)
    out = pd.DataFrame(rows)
    out["PASS"] = out.basic & (out.t >= bar) & (out.placebo_p <= 0.01) & (out.neighbours >= 0.7)
    out.to_csv(os.path.join(HERE, "volume_spike_results.csv"), index=False)
    pd.set_option("display.width", 230)
    print(out[["market", "sys", "side", "n_post", "cost_bp", "IS_bp", "OOS_bp", "HO_bp", "post_bp", "post2x_bp", "t",
               "win", "worst_pct", "basic", "placebo_p", "neighbours", "PASS"]].round(2).to_string(index=False))
    print("\nPASS:", out[out.PASS][["market", "sys", "side"]].values.tolist() or "none")


if __name__ == "__main__":
    main()

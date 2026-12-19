"""VIX term structure as a signal, oil first (pre-registered 2026-12-19, before any run; academic idea, 5-day trades).
Academic: Johnson 2017 (JFQA) "Risk premia and the VIX term structure": the slope of the VIX curve predicts future
returns; an inverted curve (short-term fear above 3-month fear) marks stress that tends to be followed by rebounds.
LORE: "VIX backwardation = capitulation, buy it"; "deep contango = complacency".
Ratio = ^VIX / ^VIX3M at the close (Yahoo, ^VIX3M from Dec 2007), known at the close.
Signal at the close: (B) ratio > 1.00 (backwardation, stress) or (C) ratio < 0.80 (deep contango, calm).
Trade: enter the market at that close, hold 5 trading days, exit at the close; one position at a time.
  Direction from in-sample only (< 2014: long if IS mean > 0, else short), then frozen.
Markets (Yahoo daily, auto-adjusted): USO, XLE, GLD, SLV, SPY, QQQ, IWM.  7 x 2 = 14 systems; Sidak 1% bar for 14.
Costs: costs.round_trip(market) per trade (Exness Standard spread; swap-free).
Periods by entry date: IS 2008-2013 (short: only ~6 years), OOS 2014-2019, HOLDOUT 2020+.
Systems with < 20 post-2014 trades: reported, not judged.
PASS (fixed): mean net > 0 in OOS AND HOLDOUT; > 0 at 2x cost post-2014; post-2014 t >= Sidak bar; random-entry placebo
(same count post-2014 from all 5-day close->close windows, same side, 2000 runs, seed 148) p <= 0.01;
neighbour check -> threshold 0.95 for (B) / 0.85 for (C) must pass "basic".
Deflated Sharpe noted (E6). Research, not financial advice.      python3 oil-brain/smallwins/vix_term.py
"""
import os, sys
import numpy as np, pandas as pd, yfinance as yf

HERE = os.path.dirname(os.path.abspath(__file__)); OB = os.path.dirname(HERE)
sys.path.insert(0, OB); sys.path.insert(0, HERE)
import costs
from turn_of_month import sidak_t
from jobs_day import evaluate

MARKETS = ["USO", "XLE", "GLD", "SLV", "SPY", "QQQ", "IWM"]; HOLD = 5
TH = {"B": (1.00, 0.95), "C": (0.80, 0.85)}


def close(sym):
    c = yf.Ticker(sym).history(period="max", auto_adjust=True).Close.dropna()
    c.index = pd.DatetimeIndex(c.index.date); return c


def trades(c, ratio, kind, th):
    rr = ratio.reindex(c.index)
    sig = (rr > th) if kind == "B" else (rr < th)
    v = c.values; s = sig.fillna(False).values; out = {}; i = 0
    while i < len(c) - HOLD:
        if s[i]: out[c.index[i]] = v[i + HOLD] / v[i] - 1; i += HOLD
        else: i += 1
    return pd.Series(out, dtype=float)


def main():
    N = len(MARKETS) * 2; bar = sidak_t(N); rng = np.random.default_rng(148); rows = []
    ratio = (close("^VIX") / close("^VIX3M")).dropna()
    print(f"{N} systems, luck bar t >= {bar:.2f}  (VIX/VIX3M > 1.00 or < 0.80, hold {HOLD} days); ratio from {ratio.index[0].date()}")
    for m in MARKETS:
        c = close(m); c = c[c.index >= ratio.index[0]]; cost = costs.round_trip(m)
        for k in ("B", "C"):
            r = trades(c, ratio, k, TH[k][0]); side = 1 if r[r.index < "2014-01-01"].mean() > 0 else -1
            row, post = evaluate(r, side, cost)
            row.update(market=m, sys=k, side="long" if side > 0 else "short", cost_bp=cost * 1e4,
                       placebo_p=np.nan, neighbours=np.nan)
            if row["n_post"] < 20: row["basic"] = False
            if row["basic"] and row["t"] >= bar:
                allw = (c.shift(-HOLD) / c - 1).dropna(); allw = allw[allw.index >= "2014-01-01"].values
                sims = [side * rng.choice(allw, size=len(post), replace=False).mean() - cost for _ in range(2000)]
                row["placebo_p"] = float((np.array(sims) >= post.mean()).mean())
                row["neighbours"] = float(evaluate(trades(c, ratio, k, TH[k][1]), side, cost)[0]["basic"])
            rows.append(row)
    out = pd.DataFrame(rows)
    out["PASS"] = out.basic & (out.t >= bar) & (out.placebo_p <= 0.01) & (out.neighbours >= 0.7)
    out.to_csv(os.path.join(HERE, "vix_term_results.csv"), index=False)
    pd.set_option("display.width", 230)
    print(out[["market", "sys", "side", "n_post", "cost_bp", "IS_bp", "OOS_bp", "HO_bp", "post_bp", "post2x_bp", "t",
               "win", "worst_pct", "basic", "placebo_p", "neighbours", "PASS"]].round(2).to_string(index=False))
    print("\nPASS:", out[out.PASS][["market", "sys", "side"]].values.tolist() or "none")


if __name__ == "__main__":
    main()

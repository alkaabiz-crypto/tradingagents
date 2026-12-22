"""Credit stress breakouts (pre-registered 2026-12-22, before any run; academic idea, 5-day trades).
Academic: Gilchrist & Zakrajsek 2012 (AER) "Credit spreads and business cycle fluctuations" (credit spreads lead the
economy); LORE: "credit leads equities" / "watch HYG". Ties to our fear lead (buy QQQ after fear, BRAIN.md).
Credit gauge = HYG / IEF price ratio (junk bonds vs Treasuries; falls when credit spreads widen). HYG starts 2007-04,
so the in-sample period is short (2007-2013, includes 2008).
Signal at the close: the ratio closes at a new 20-day low (U = stress, spreads widening) or a new 20-day high
(D = easing), vs the prior 20 days excluding today (known at the close).
Trade: enter the market at that close, hold 5 trading days, exit at the close; one position at a time.
  Direction from in-sample only (< 2014: long if IS mean > 0, else short), then frozen.
Markets (Yahoo daily, auto-adjusted): USO, XLE, GLD, SLV, SPY, QQQ, IWM.  7 x 2 = 14 systems; Sidak 1% bar for 14.
Costs: costs.round_trip(market) per trade (Exness Standard spread; swap-free).
Periods by entry date: IS < 2014, OOS 2014-2019, HOLDOUT 2020+. Systems with < 20 post-2014 trades: reported, not judged.
PASS (fixed): mean net > 0 in OOS AND HOLDOUT; > 0 at 2x cost post-2014; post-2014 t >= Sidak bar; random-entry placebo
(same count post-2014 from all 5-day close->close windows, same side, 2000 runs, seed 151) p <= 0.01;
neighbour check -> a 10-day breakout must pass "basic".
Deflated Sharpe noted (E6). Research, not financial advice.      python3 oil-brain/smallwins/credit_stress.py
"""
import os, sys
import numpy as np, pandas as pd, yfinance as yf

HERE = os.path.dirname(os.path.abspath(__file__)); OB = os.path.dirname(HERE)
sys.path.insert(0, OB); sys.path.insert(0, HERE)
import costs
from turn_of_month import sidak_t
from jobs_day import evaluate

MARKETS = ["USO", "XLE", "GLD", "SLV", "SPY", "QQQ", "IWM"]; HOLD = 5


def close(sym):
    c = yf.Ticker(sym).history(period="max", auto_adjust=True).Close.dropna()
    c.index = pd.DatetimeIndex(c.index.date); return c


def signal(ratio, n, kind):
    return ratio < ratio.shift(1).rolling(n).min() if kind == "U" else ratio > ratio.shift(1).rolling(n).max()


def trades(c, sig):
    s = sig.reindex(c.index).fillna(False).values; v = c.values; out = {}; i = 0
    while i < len(c) - HOLD:
        if s[i]: out[c.index[i]] = v[i + HOLD] / v[i] - 1; i += HOLD
        else: i += 1
    return pd.Series(out, dtype=float)


def main():
    N = len(MARKETS) * 2; bar = sidak_t(N); rng = np.random.default_rng(151); rows = []
    h, f = close("HYG"), close("IEF"); dxy = (h / f).dropna()
    print(f"{N} systems, luck bar t >= {bar:.2f}  (HYG/IEF at a new 20-day low = stress U / high = easing D, hold {HOLD} days)")
    for m in MARKETS:
        c = close(m); cost = costs.round_trip(m)
        for k in ("U", "D"):
            r = trades(c, signal(dxy, 20, k)); side = 1 if r[r.index < "2014-01-01"].mean() > 0 else -1
            row, post = evaluate(r, side, cost)
            row.update(market=m, sys=k, side="long" if side > 0 else "short", cost_bp=cost * 1e4,
                       placebo_p=np.nan, neighbours=np.nan)
            if row["n_post"] < 20: row["basic"] = False
            if row["basic"] and row["t"] >= bar:
                allw = (c.shift(-HOLD) / c - 1).dropna(); allw = allw[allw.index >= "2014-01-01"].values
                sims = [side * rng.choice(allw, size=len(post), replace=False).mean() - cost for _ in range(2000)]
                row["placebo_p"] = float((np.array(sims) >= post.mean()).mean())
                row["neighbours"] = float(evaluate(trades(c, signal(dxy, 10, k)), side, cost)[0]["basic"])
            rows.append(row)
    out = pd.DataFrame(rows)
    out["PASS"] = out.basic & (out.t >= bar) & (out.placebo_p <= 0.01) & (out.neighbours >= 0.7)
    out.to_csv(os.path.join(HERE, "credit_stress_results.csv"), index=False)
    pd.set_option("display.width", 230)
    print(out[["market", "sys", "side", "n_post", "cost_bp", "IS_bp", "OOS_bp", "HO_bp", "post_bp", "post2x_bp", "t",
               "win", "worst_pct", "basic", "placebo_p", "neighbours", "PASS"]].round(2).to_string(index=False))
    print("\nPASS:", out[out.PASS][["market", "sys", "side"]].values.tolist() or "none")


if __name__ == "__main__":
    main()

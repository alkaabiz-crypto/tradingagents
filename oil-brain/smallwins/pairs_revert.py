"""Pairs spread stretch, oil first (pre-registered 2026-12-18, before any run; academic idea, 5-day two-leg trades).
Academic: Gatev, Goetzmann & Rouwenhorst 2006 (RFS) "Pairs trading": when two related prices drift apart, the gap tends
to close (relative mean reversion). LORE: "the laggard catches up".
Spread = log(A / B). z = (spread - 20-day mean) / 20-day sd, both from the 20 days BEFORE today (known at the close).
Signal at the close: (H) z > +2 (A rich vs B) or (L) z < -2 (A cheap vs B).
Trade: enter both legs at that close, hold 5 trading days, exit at the close; return = side x (rA - rB), one at a time.
  Side from in-sample only (< 2014: +1 if IS mean of (rA - rB) > 0, else -1), then frozen.
Pairs (A, B): USO/XLE, USO/SPY, XLE/SPY, GLD/SLV, SPY/QQQ, SPY/IWM, QQQ/IWM.  7 pairs x 2 = 14 systems; Sidak 1% bar.
Costs: costs.round_trip(A) + costs.round_trip(B) per trade (Exness Standard spreads, swap-free).
Periods by entry date: IS < 2014, OOS 2014-2019, HOLDOUT 2020+. Systems with < 20 post-2014 trades: reported, not judged.
PASS (fixed): mean net > 0 in OOS AND HOLDOUT; > 0 at 2x cost post-2014; post-2014 t >= Sidak bar; random-entry placebo
(same count post-2014 from all 5-day spread returns, same side, 2000 runs, seed 147) p <= 0.01;
neighbour check -> the |z| > 1.5 threshold must pass "basic".
Deflated Sharpe noted (E6). Research, not financial advice.      python3 oil-brain/smallwins/pairs_revert.py
"""
import os, sys
import numpy as np, pandas as pd, yfinance as yf

HERE = os.path.dirname(os.path.abspath(__file__)); OB = os.path.dirname(HERE)
sys.path.insert(0, OB); sys.path.insert(0, HERE)
import costs
from turn_of_month import sidak_t
from jobs_day import evaluate

PAIRS = [("USO", "XLE"), ("USO", "SPY"), ("XLE", "SPY"), ("GLD", "SLV"), ("SPY", "QQQ"), ("SPY", "IWM"), ("QQQ", "IWM")]
HOLD = 5; _c = {}


def close(sym):
    if sym not in _c:
        c = yf.Ticker(sym).history(period="max", auto_adjust=True).Close.dropna()
        c.index = pd.DatetimeIndex(c.index.date); _c[sym] = c
    return _c[sym]


def trades(a, b, zth, kind):
    df = pd.concat([close(a), close(b)], axis=1, keys=["A", "B"]).dropna()
    s = np.log(df.A / df.B); m = s.shift(1).rolling(20).mean(); sd = s.shift(1).rolling(20).std()
    z = (s - m) / sd
    sig = (z > zth) if kind == "H" else (z < -zth)
    fwd = (df.A.shift(-HOLD) / df.A - 1) - (df.B.shift(-HOLD) / df.B - 1)
    v = fwd.values; g = sig.values; out = {}; i = 0
    while i < len(df) - HOLD:
        if g[i] and not np.isnan(v[i]): out[df.index[i]] = v[i]; i += HOLD
        else: i += 1
    return pd.Series(out, dtype=float), fwd.dropna()


def main():
    N = len(PAIRS) * 2; bar = sidak_t(N); rng = np.random.default_rng(147); rows = []
    print(f"{N} systems, luck bar t >= {bar:.2f}  (pair spread |z| > 2 vs last 20 days, hold {HOLD} days)")
    for a, b in PAIRS:
        cost = costs.round_trip(a) + costs.round_trip(b)
        for k in ("H", "L"):
            r, allr = trades(a, b, 2.0, k); side = 1 if r[r.index < "2014-01-01"].mean() > 0 else -1
            row, post = evaluate(r, side, cost)
            row.update(pair=f"{a}/{b}", sys=k, side="long A/short B" if side > 0 else "short A/long B",
                       cost_bp=cost * 1e4, placebo_p=np.nan, neighbours=np.nan)
            if row["n_post"] < 20: row["basic"] = False
            if row["basic"] and row["t"] >= bar:
                pool = allr[allr.index >= "2014-01-01"].values
                sims = [side * rng.choice(pool, size=len(post), replace=False).mean() - cost for _ in range(2000)]
                row["placebo_p"] = float((np.array(sims) >= post.mean()).mean())
                row["neighbours"] = float(evaluate(trades(a, b, 1.5, k)[0], side, cost)[0]["basic"])
            rows.append(row)
    out = pd.DataFrame(rows)
    out["PASS"] = out.basic & (out.t >= bar) & (out.placebo_p <= 0.01) & (out.neighbours >= 0.7)
    out.to_csv(os.path.join(HERE, "pairs_revert_results.csv"), index=False)
    pd.set_option("display.width", 240)
    print(out[["pair", "sys", "side", "n_post", "cost_bp", "IS_bp", "OOS_bp", "HO_bp", "post_bp", "post2x_bp", "t",
               "win", "worst_pct", "basic", "placebo_p", "neighbours", "PASS"]].round(2).to_string(index=False))
    print("\nPASS:", out[out.PASS][["pair", "sys", "side"]].values.tolist() or "none")


if __name__ == "__main__":
    main()

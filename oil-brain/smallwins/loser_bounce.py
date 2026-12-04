"""Short-term reversal: buy last week's loser (pre-registered 2026-12-04, before any run; academic idea, oil first).
Academic: stocks that fell most over the past week/month tend to bounce the next week (Jegadeesh 1990 JF "Evidence of
predictable behavior of security returns"; Lehmann 1990 QJE "Fads, martingales and market efficiency"; Da, Liu &
Schaumburg 2014 "A closer look at the short-term return reversal": strongest WITHIN an industry, where losers fell for
no fundamental reason). Unknown whether it pays on CFD spreads since 2014.
Universes (Yahoo daily closes, auto-adjusted; a stock counts on a day only if it has a price):
  ENERGY: XOM CVX COP OXY EOG SLB PSX MPC VLO HAL DVN (oil first: within-industry reversal)
  SECTORS: XLE XLF XLK XLV XLY XLP XLI XLU XLB
Every 5 trading days (non-overlapping), at the close: rank by the past L-day return, L in {5, 20}.
Portfolios: "long loser" = buy the single worst; "loser - winner" = long worst, short best (equal $).
Hold 5 trading days, exit at the close.  2 universes x 2 lookbacks x 2 portfolios = 8 systems; Sidak 1% bar for 8.
Costs: costs.round_trip(ticker) per leg (stock CFD default 10 bp; ETFs map through YAHOO_TO_EXNESS, else stock CFD).
Periods by entry: IS < 2014, OOS 2014-2019, HOLDOUT 2020+.
PASS (fixed): mean net > 0 in OOS AND HOLDOUT; > 0 at 2x cost post-2014; post-2014 t >= Sidak bar; random-pick
placebo (same dates, random stock(s) instead of the loser/winner, 2000 runs, seed 135) p <= 0.01; neighbours
(L = 3 and 10 for L 5; L = 10 and 40 for L 20) >= 70% pass the basic gates. Deflated Sharpe noted (E6).
Research, not financial advice.      python3 oil-brain/smallwins/loser_bounce.py
"""
import os, sys
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__)); OB = os.path.dirname(HERE)
sys.path.insert(0, OB); sys.path.insert(0, HERE)
import costs
from turn_of_month import sidak_t, tstat, closes

UNIVERSES = {"ENERGY": "XOM CVX COP OXY EOG SLB PSX MPC VLO HAL DVN".split(),
             "SECTORS": "XLE XLF XLK XLV XLY XLP XLI XLU XLB".split()}
LOOKS = {5: (3, 10), 20: (10, 40)}
PORTS = ["long loser", "loser - winner"]
H = 5


def panel(tickers):
    return pd.concat([closes(t) for t in tickers], axis=1, keys=tickers, sort=True)


def picks(px, L):
    """entry index i (every H days), loser and winner by past-L return among stocks with prices at i-L, i, i+H."""
    v = px.values; out = []
    for i in range(L, len(px) - H, H):
        past = v[i] / v[i - L] - 1; fwd = v[i + H] / v[i] - 1
        ok = ~np.isnan(past) & ~np.isnan(fwd)
        if ok.sum() < 4: continue
        idx = np.where(ok)[0]
        out.append((i, idx[np.argmin(past[idx])], idx[np.argmax(past[idx])], idx, fwd))
    return out


def rets(px, L, port, cost, rng=None):
    r, d = [], []
    for i, lo, hi, idx, fwd in picks(px, L):
        if rng is not None:
            lo, hi = rng.choice(idx, size=2, replace=False)
        x = fwd[lo] - cost[lo] if port == "long loser" else (fwd[lo] - fwd[hi]) / 2 - (cost[lo] + cost[hi]) / 2
        r.append(x); d.append(px.index[i])
    return pd.Series(r, index=pd.DatetimeIndex(d), dtype=float)


def evaluate(px, L, port, cost):
    r = rets(px, L, port, cost); post = r[r.index >= "2014-01-01"]
    c = np.mean(cost) if port == "long loser" else np.mean(cost)
    seg = lambda lo, hi: r[(r.index >= lo) & (r.index < hi)].mean() * 1e4
    row = dict(n_post=len(post), IS_bp=seg("1900", "2014-01-01"), OOS_bp=seg("2014-01-01", "2020-01-01"),
               HO_bp=seg("2020-01-01", "2100"), post_bp=post.mean() * 1e4, post2x_bp=(post.mean() - c) * 1e4,
               t=tstat(post), win=float((post > 0).mean()), worst_pct=post.min() * 100)
    row["basic"] = bool(row["OOS_bp"] > 0 and row["HO_bp"] > 0 and row["post2x_bp"] > 0)
    return row, post


def main():
    N = len(UNIVERSES) * len(LOOKS) * len(PORTS); bar = sidak_t(N); rows = []
    print(f"{N} systems, luck bar t >= {bar:.2f}")
    for u, tick in UNIVERSES.items():
        px = panel(tick); cost = np.array([costs.round_trip(t) for t in tick])
        for L, nb in LOOKS.items():
            for port in PORTS:
                row, post = evaluate(px, L, port, cost)
                row.update(universe=u, L=L, port=port, cost_bp=float(np.mean(cost)) * 1e4, placebo_p=np.nan, neighbours=np.nan)
                if row["basic"] and row["t"] >= bar:
                    rng = np.random.default_rng(135); pp = px[px.index >= px.index[0]]
                    sims = []
                    for _ in range(2000):
                        s = rets(px, L, port, cost, rng); sims.append(s[s.index >= "2014-01-01"].mean())
                    row["placebo_p"] = float((np.array(sims) >= post.mean()).mean())
                    row["neighbours"] = float(np.mean([evaluate(px, l2, port, cost)[0]["basic"] for l2 in nb]))
                rows.append(row)
    out = pd.DataFrame(rows)
    out["PASS"] = out.basic & (out.t >= bar) & (out.placebo_p <= 0.01) & (out.neighbours >= 0.7)
    out.to_csv(os.path.join(HERE, "loser_bounce_results.csv"), index=False)
    pd.set_option("display.width", 220)
    print(out[["universe", "L", "port", "n_post", "cost_bp", "IS_bp", "OOS_bp", "HO_bp", "post_bp", "post2x_bp", "t",
               "win", "worst_pct", "basic", "placebo_p", "neighbours", "PASS"]].round(2).to_string(index=False))
    print("\nPASS:", out[out.PASS][["universe", "L", "port"]].values.tolist() or "none")


if __name__ == "__main__":
    main()

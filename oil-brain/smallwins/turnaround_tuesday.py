"""Turnaround Tuesday, oil first (pre-registered 2026-12-10, before any run; trader lore + academic, small 1-day trades).
Idea: after a DOWN Monday, US stocks tend to bounce on Tuesday ("Turnaround Tuesday"; Connors & Alvarez,
"Short Term Trading Strategies That Work" 2008 = LORE; academic: Abraham & Ikenberry 1994 JFQA "The individual
investor and the weekend effect" -- Monday declines are followed by Tuesday reversals, mostly by individuals' selling).
Snooping note: the unconditional weekday test (weekday.py, 2026-12-05) already showed Tuesday close->close is not
an edge alone; this test is CONDITIONAL on a down Monday and was not looked at.
Markets (Yahoo daily, auto-adjusted): USO, XLE, GLD, SLV, SPY, QQQ, IWM (gap_fade.MARKETS).
Trade (LONG only, the hypothesis' side): buy at Monday's close, sell at Tuesday's close (the day after; if Tuesday is a
  holiday, the next trading day). Signal variants:
  A: Monday close < Friday close (any down Monday)
  B: Monday down AND Friday down (two down closes into Monday)
  7 markets x 2 variants = 14 systems; luck bar Sidak 1% for 14.
Costs: costs.round_trip(market) per trade (Exness Standard spread; swap-free).
Periods by trade date: IS < 2014, OOS 2014-2019, HOLDOUT 2020+.
PASS (fixed): mean net > 0 in OOS AND HOLDOUT; > 0 at 2x cost post-2014; post-2014 t >= Sidak bar; random-day
placebo (same number of post-2014 days drawn from all close->close days, long, 2000 runs, seed 139) p <= 0.01;
neighbours = same signal held 2 days (to Wednesday close) and the other variant -> >= 70% (both) pass the basic gates.
Deflated Sharpe noted (E6). Research, not financial advice.      python3 oil-brain/smallwins/turnaround_tuesday.py
"""
import os, sys
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__)); OB = os.path.dirname(HERE)
sys.path.insert(0, OB); sys.path.insert(0, HERE)
import costs
from turn_of_month import sidak_t, tstat
from gap_fade import MARKETS, ohlc


def evaluate(r, cost):
    r = r.dropna() - cost; post = r[r.index >= "2014-01-01"]
    seg = lambda lo, hi: r[(r.index >= lo) & (r.index < hi)].mean() * 1e4
    row = dict(n_post=len(post), IS_bp=seg("1900", "2014-01-01"), OOS_bp=seg("2014-01-01", "2020-01-01"),
               HO_bp=seg("2020-01-01", "2100"), post_bp=post.mean() * 1e4, post2x_bp=(post.mean() - cost) * 1e4,
               t=tstat(post), win=float((post > 0).mean()), worst_pct=post.min() * 100)
    row["basic"] = bool(row["OOS_bp"] > 0 and row["HO_bp"] > 0 and row["post2x_bp"] > 0)
    return row, post


def signal_returns(c, variant, hold):
    """Return of buying at the signal Monday's close and selling `hold` trading days later, indexed by entry date."""
    r = c.pct_change(); mon = c.index.dayofweek == 0
    sig = mon & (r < 0)
    if variant == "B":
        sig = sig & (r.shift(1) < 0) & (pd.Series(c.index.dayofweek, index=c.index).shift(1) == 4)
    fwd = c.shift(-hold) / c - 1
    return fwd[sig]


def main():
    N = len(MARKETS) * 2; bar = sidak_t(N); rng = np.random.default_rng(139); rows = []
    print(f"{N} systems, luck bar t >= {bar:.2f}")
    for m in MARKETS:
        c = ohlc(m).Close.dropna(); cost = costs.round_trip(m)
        allpost = c.pct_change().dropna(); allpost = allpost[allpost.index >= "2014-01-01"].values
        for v in ("A", "B"):
            row, post = evaluate(signal_returns(c, v, 1), cost)
            row.update(market=m, variant=v, cost_bp=cost * 1e4, placebo_p=np.nan, neighbours=np.nan)
            if row["basic"] and row["t"] >= bar:
                sims = [rng.choice(allpost, size=len(post), replace=False).mean() - cost for _ in range(2000)]
                row["placebo_p"] = float((np.array(sims) >= post.mean()).mean())
                other = "B" if v == "A" else "A"
                row["neighbours"] = float(np.mean([evaluate(signal_returns(c, v, 2), cost)[0]["basic"],
                                                   evaluate(signal_returns(c, other, 1), cost)[0]["basic"]]))
            rows.append(row)
    out = pd.DataFrame(rows)
    out["PASS"] = out.basic & (out.t >= bar) & (out.placebo_p <= 0.01) & (out.neighbours >= 0.7)
    out.to_csv(os.path.join(HERE, "turnaround_tuesday_results.csv"), index=False)
    pd.set_option("display.width", 220)
    print(out[["market", "variant", "n_post", "cost_bp", "IS_bp", "OOS_bp", "HO_bp", "post_bp", "post2x_bp", "t",
               "win", "worst_pct", "basic", "placebo_p", "neighbours", "PASS"]].round(2).to_string(index=False))
    print("\nPASS:", out[out.PASS][["market", "variant"]].values.tolist() or "none")


if __name__ == "__main__":
    main()

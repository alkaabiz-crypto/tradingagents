"""Lunar-cycle effect, oil first (pre-registered 2026-12-13, before any run; academic idea).
Academic: Dichev & Janes 2003 (Journal of Investing) "Lunar cycle effects in stock returns" and Yuan, Zheng & Zhu 2006
(Journal of Empirical Finance) "Are investors moonstruck?": stock returns are higher in the ~15 days around the NEW
moon than around the full moon (a mood effect; a few bp a day, in many countries).
Moon phase computed from the mean synodic month (29.530588853 days) and the new moon of 2000-01-06 18:14 UTC; this can
be off by up to ~half a day against the true moon (stated up front; that only blurs a 15-day window a little).
Markets (Yahoo daily, auto-adjusted): USO, XLE, GLD, SLV, SPY, QQQ, IWM (gap_fade.MARKETS).
Systems: (N) hold the new-moon half: every trading day whose moon age is within 7.38 days of a new moon, compounded
  into one trade per lunar cycle (dated at its last day);
  (D) the single trading day closest to each new moon, close->close (1 day).
  Direction from in-sample only (< 2014: long if IS mean > 0, else short), then frozen.
  7 markets x 2 = 14 systems; luck bar Sidak 1% for 14.
Costs: costs.round_trip(market) per trade (Exness Standard spread; swap-free).
Periods by trade date: IS < 2014, OOS 2014-2019, HOLDOUT 2020+.
PASS (fixed): mean net > 0 in OOS AND HOLDOUT; > 0 at 2x cost post-2014; post-2014 t >= Sidak bar; random-window placebo
(same count post-2014 drawn from all close->close windows of the trade's median length, same side, 2000 runs, seed 142)
p <= 0.01; neighbour check -> N: the narrower +/-5-day window must pass "basic"; D: the next trading day must pass
"basic". The full-moon half is reported as the contrast (the paper says it should be worse).
Deflated Sharpe noted (E6). Research, not financial advice.      python3 oil-brain/smallwins/lunar.py
"""
import os, sys
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__)); OB = os.path.dirname(HERE)
sys.path.insert(0, OB); sys.path.insert(0, HERE)
import costs
from turn_of_month import sidak_t
from gap_fade import MARKETS, ohlc
from jobs_day import evaluate

P = 29.530588853; EPOCH = pd.Timestamp("2000-01-06 18:14")


def moon(idx):
    """Signed days from the nearest new moon (−P/2..P/2) and the lunar-cycle number, for close times (~21:00 UTC)."""
    x = ((idx + pd.Timedelta(hours=21)) - EPOCH) / pd.Timedelta(days=1) / P
    cyc = np.round(x); return pd.Series((x - cyc) * P, index=idx), pd.Series(cyc.astype(int), index=idx)


def window_trades(cc, dist, cyc, half, full=False):
    d = (dist.abs() - P / 2).abs() if full else dist.abs()
    if full:  # full-moon half: group by the cycle boundary instead
        cyc = pd.Series(np.floor((dist + cyc * P) / P + 0.5 - 0.5).astype(int), index=dist.index)
    m = d <= half; g = (1 + cc[m]).groupby(cyc[m])
    r = g.prod() - 1; last = cc[m].index.to_series().groupby(cyc[m]).max(); n = g.size()
    keep = n >= 3
    return pd.Series(r[keep].values, index=pd.DatetimeIndex(last[keep].values)), int(n[keep].median())


def main():
    N = len(MARKETS) * 2; bar = sidak_t(N); rng = np.random.default_rng(142); rows = []
    print(f"{N} systems, luck bar t >= {bar:.2f}  (new-moon half vs nearest-day)")
    for m in MARKETS:
        d = ohlc(m); cost = costs.round_trip(m); c = d.Close.dropna(); cc = (c / c.shift(1) - 1).dropna()
        dist, cyc = moon(cc.index)
        nearest = dist.abs().groupby(cyc).idxmin(); nearest = pd.DatetimeIndex(nearest.values)
        for k in ("N", "D"):
            if k == "N": r, L = window_trades(cc, dist, cyc, 7.38)
            else: r, L = cc.reindex(nearest), 1
            side = 1 if r[r.index < "2014-01-01"].mean() > 0 else -1
            row, post = evaluate(r, side, cost)
            contrast = window_trades(cc, dist, cyc, 7.38, full=True)[0] if k == "N" else \
                cc.reindex(pd.DatetimeIndex((dist.abs() - P / 2).abs().groupby(cyc).idxmin().values))
            row.update(market=m, sys=k, side="long" if side > 0 else "short", cost_bp=cost * 1e4, days=L,
                       placebo_p=np.nan, neighbours=np.nan, fullmoon_bp=evaluate(contrast, side, cost)[0]["post_bp"])
            if row["basic"] and row["t"] >= bar:
                allw = (c / c.shift(L) - 1).dropna(); allw = allw[allw.index >= "2014-01-01"].values
                sims = [side * rng.choice(allw, size=len(post), replace=False).mean() - cost for _ in range(2000)]
                row["placebo_p"] = float((np.array(sims) >= post.mean()).mean())
                if k == "N": nb = window_trades(cc, dist, cyc, 5.0)[0]
                else:
                    pos = cc.index.get_indexer(nearest) + 1; nb = cc.iloc[pos[pos < len(cc)]]
                row["neighbours"] = float(evaluate(nb, side, cost)[0]["basic"])
            rows.append(row)
    out = pd.DataFrame(rows)
    out["PASS"] = out.basic & (out.t >= bar) & (out.placebo_p <= 0.01) & (out.neighbours >= 0.7)
    out.to_csv(os.path.join(HERE, "lunar_results.csv"), index=False)
    pd.set_option("display.width", 230)
    print(out[["market", "sys", "side", "days", "n_post", "cost_bp", "IS_bp", "OOS_bp", "HO_bp", "post_bp", "post2x_bp",
               "t", "win", "worst_pct", "fullmoon_bp", "basic", "placebo_p", "neighbours", "PASS"]].round(2).to_string(index=False))
    print("\nPASS:", out[out.PASS][["market", "sys", "side"]].values.tolist() or "none")


if __name__ == "__main__":
    main()

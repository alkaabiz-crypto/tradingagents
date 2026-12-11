"""Jobs-report (NFP) day effect, oil first (pre-registered 2026-12-11, before any run; academic idea, small 1-day trades).
Academic: Savor & Wilson 2013 (JFQA) "How much do investors care about macroeconomic risk? Evidence from scheduled
economic announcement days": stock returns are much higher on days with scheduled macro news (jobs, CPI, FOMC).
The US jobs report (Non-Farm Payrolls) comes out at 8:30 New York time, usually on the FIRST FRIDAY of the month.
Approximation (stated up front): announcement day = first Friday of each month (a few months it is the second Friday,
or another day after shutdowns/holidays; those errors only dilute an effect).
Markets (Yahoo daily, auto-adjusted): USO, XLE, GLD, SLV, SPY, QQQ, IWM (gap_fade.MARKETS).
Systems: hold one day close->close on (D) the jobs day itself and (P) the day before it (pre-announcement drift);
  direction from in-sample only (< 2014: long if IS mean > 0, else short), then frozen.
  7 markets x 2 = 14 systems; luck bar Sidak 1% for 14.
Costs: costs.round_trip(market) per trade (Exness Standard spread; swap-free).
Periods by trade date: IS < 2014, OOS 2014-2019, HOLDOUT 2020+.
PASS (fixed): mean net > 0 in OOS AND HOLDOUT; > 0 at 2x cost post-2014; post-2014 t >= Sidak bar; random-day placebo
(same count post-2014 from all close->close days, same side, 2000 runs, seed 140) p <= 0.01; neighbours = the same
day's open->close leg and the SECOND Friday (a non-jobs Friday, opposite check: should NOT carry the effect -> it is
counted as a neighbour pass only for the open->close leg; the second-Friday number is reported) -> open->close leg passes.
Deflated Sharpe noted (E6). Research, not financial advice.      python3 oil-brain/smallwins/jobs_day.py
"""
import os, sys
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__)); OB = os.path.dirname(HERE)
sys.path.insert(0, OB); sys.path.insert(0, HERE)
import costs
from turn_of_month import sidak_t, tstat
from gap_fade import MARKETS, ohlc


def nth_friday(idx, n):
    s = pd.Series(idx, index=idx)
    fri = s[idx.day_of_week == 4]
    rank = fri.groupby([fri.index.year, fri.index.month]).cumcount() + 1
    return pd.DatetimeIndex(rank[rank == n].index)


def evaluate(r, side, cost):
    r = side * r.dropna() - cost; post = r[r.index >= "2014-01-01"]
    seg = lambda lo, hi: r[(r.index >= lo) & (r.index < hi)].mean() * 1e4
    row = dict(n_post=len(post), IS_bp=seg("1900", "2014-01-01"), OOS_bp=seg("2014-01-01", "2020-01-01"),
               HO_bp=seg("2020-01-01", "2100"), post_bp=post.mean() * 1e4, post2x_bp=(post.mean() - cost) * 1e4,
               t=tstat(post), win=float((post > 0).mean()), worst_pct=post.min() * 100)
    row["basic"] = bool(row["OOS_bp"] > 0 and row["HO_bp"] > 0 and row["post2x_bp"] > 0)
    return row, post


def main():
    N = len(MARKETS) * 2; bar = sidak_t(N); rng = np.random.default_rng(140); rows = []
    print(f"{N} systems, luck bar t >= {bar:.2f}  (jobs day = first Friday of the month, an approximation)")
    for m in MARKETS:
        d = ohlc(m); cost = costs.round_trip(m); cc = (d.Close / d.Close.shift(1) - 1).dropna()
        allpost = cc[cc.index >= "2014-01-01"].values
        jd = nth_friday(cc.index, 1); pos = cc.index.get_indexer(jd)
        days = {"D": jd, "P": cc.index[pos[pos > 0] - 1]}
        for k, idx in days.items():
            r = cc.reindex(idx); side = 1 if r[r.index < "2014-01-01"].mean() > 0 else -1
            row, post = evaluate(r, side, cost)
            row.update(market=m, day=k, side="long" if side > 0 else "short", cost_bp=cost * 1e4,
                       placebo_p=np.nan, neighbours=np.nan,
                       second_fri_bp=evaluate(cc.reindex(nth_friday(cc.index, 2)), side, cost)[0]["post_bp"])
            if row["basic"] and row["t"] >= bar:
                sims = [side * rng.choice(allpost, size=len(post), replace=False).mean() - cost for _ in range(2000)]
                row["placebo_p"] = float((np.array(sims) >= post.mean()).mean())
                idx_oc = idx if k == "D" else idx
                row["neighbours"] = float(evaluate(d.oc.reindex(idx_oc), side, cost)[0]["basic"])
            rows.append(row)
    out = pd.DataFrame(rows)
    out["PASS"] = out.basic & (out.t >= bar) & (out.placebo_p <= 0.01) & (out.neighbours >= 0.7)
    out.to_csv(os.path.join(HERE, "jobs_day_results.csv"), index=False)
    pd.set_option("display.width", 230)
    print(out[["market", "day", "side", "n_post", "cost_bp", "IS_bp", "OOS_bp", "HO_bp", "post_bp", "post2x_bp", "t",
               "win", "worst_pct", "second_fri_bp", "basic", "placebo_p", "neighbours", "PASS"]].round(2).to_string(index=False))
    print("\nPASS:", out[out.PASS][["market", "day", "side"]].values.tolist() or "none")


if __name__ == "__main__":
    main()

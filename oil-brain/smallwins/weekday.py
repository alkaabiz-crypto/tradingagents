"""Day-of-week effect, oil first (pre-registered 2026-12-05, before any run; old academic idea, small 1-day trades).
Academic: returns differ by weekday (French 1980 JFE "Stock returns and the weekend effect": Mondays negative;
Gibbons & Hess 1981; later work says the US equity weekend effect faded after the 1990s, e.g. Schwert 2003).
Ours: QQQ IBS dips entered on Monday did better (ibs_weekday.py). Unknown for oil, metals and indexes on CFD spreads.
Markets (Yahoo daily, auto-adjusted): USO, XLE, GLD, SLV, SPY, QQQ, IWM (same as gap_fade.py).
Trade: hold one trading day, close(prev day) -> close(day D), for D in Mon..Fri (the day whose return is taken).
Direction is chosen ONLY from in-sample (< 2014): long if the IS mean is > 0, else short; then frozen.
  7 markets x 5 weekdays = 35 systems; luck bar Sidak 1% for 35 (direction choice is part of each system).
Costs: costs.round_trip(market) per trade (Exness Standard spread; swap-free, so holding overnight costs nothing more).
Periods by trade date: IS < 2014, OOS 2014-2019, HOLDOUT 2020+.
PASS (fixed): mean net > 0 in OOS AND HOLDOUT; > 0 at 2x cost post-2014; post-2014 t >= Sidak bar; random-day
placebo (same number of post-2014 days, same side, close->close, 2000 runs, seed 136) p <= 0.01; neighbours (same
weekday, open->close and prev close->open legs, same side) >= 70% pass the basic gates (i.e. both). Deflated Sharpe noted (E6).
Research, not financial advice.      python3 oil-brain/smallwins/weekday.py
"""
import os, sys
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__)); OB = os.path.dirname(HERE)
sys.path.insert(0, OB); sys.path.insert(0, HERE)
import costs
from turn_of_month import sidak_t, tstat
from gap_fade import MARKETS, ohlc

DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri"]


def legs(d):
    pc = d.Close.shift(1)
    return {"cc": d.Close / pc - 1, "oc": d.oc, "co": d.Open / pc - 1}


def evaluate(r, side, cost):
    r = side * r - cost; post = r[r.index >= "2014-01-01"]
    seg = lambda lo, hi: r[(r.index >= lo) & (r.index < hi)].mean() * 1e4
    row = dict(n_post=len(post), IS_bp=seg("1900", "2014-01-01"), OOS_bp=seg("2014-01-01", "2020-01-01"),
               HO_bp=seg("2020-01-01", "2100"), post_bp=post.mean() * 1e4, post2x_bp=(post.mean() - cost) * 1e4,
               t=tstat(post), win=float((post > 0).mean()), worst_pct=post.min() * 100)
    row["basic"] = bool(row["OOS_bp"] > 0 and row["HO_bp"] > 0 and row["post2x_bp"] > 0)
    return row, post


def main():
    N = len(MARKETS) * len(DAYS); bar = sidak_t(N); rng = np.random.default_rng(136); rows = []
    print(f"{N} systems, luck bar t >= {bar:.2f}")
    for m in MARKETS:
        d = ohlc(m); cost = costs.round_trip(m); L = {k: v.dropna() for k, v in legs(d).items()}
        cc_post = L["cc"][L["cc"].index >= "2014-01-01"].values
        for k, day in enumerate(DAYS):
            on = lambda s: s[s.index.dayofweek == k]
            r = on(L["cc"]); side = 1 if r[r.index < "2014-01-01"].mean() > 0 else -1
            row, post = evaluate(r, side, cost)
            row.update(market=m, day=day, side="long" if side > 0 else "short", cost_bp=cost * 1e4,
                       placebo_p=np.nan, neighbours=np.nan)
            if row["basic"] and row["t"] >= bar:
                sims = [side * rng.choice(cc_post, size=len(post), replace=False).mean() - cost for _ in range(2000)]
                row["placebo_p"] = float((np.array(sims) >= post.mean()).mean())
                row["neighbours"] = float(np.mean([evaluate(on(L[g]), side, cost)[0]["basic"] for g in ("oc", "co")]))
            rows.append(row)
    out = pd.DataFrame(rows)
    out["PASS"] = out.basic & (out.t >= bar) & (out.placebo_p <= 0.01) & (out.neighbours >= 0.7)
    out.to_csv(os.path.join(HERE, "weekday_results.csv"), index=False)
    pd.set_option("display.width", 220)
    print(out[["market", "day", "side", "n_post", "cost_bp", "IS_bp", "OOS_bp", "HO_bp", "post_bp", "post2x_bp", "t",
               "win", "worst_pct", "basic", "placebo_p", "neighbours", "PASS"]].round(2).to_string(index=False))
    print("\nPASS:", out[out.PASS][["market", "day", "side"]].values.tolist() or "none")


if __name__ == "__main__":
    main()

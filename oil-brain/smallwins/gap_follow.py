"""Opening-gap CONTINUATION (pre-registered 2026-12-03, before any run; asked for by the user).
WARNING (data snooping): this is the mirror of gap_fade.py, which ran on the same data today and showed that fading
gaps loses (gaps tend to continue). So this idea was picked AFTER seeing the data. To be fair, the luck bar counts
BOTH tests: Sidak 1% for 14 + 14 = 28 systems. A pass here would still need fresh 2027 data before any sleeve.
Academic: intraday momentum / continuation after overnight news (Gao, Han, Li & Zhou 2018 JFE "Market intraday
momentum"; Lou, Polk & Skouras 2019).
Same markets, gap and ATR definitions as gap_fade.py: USO, XLE, GLD, SLV, SPY, QQQ, IWM; gap = open / prev close - 1;
signal |gap| >= 0.3 ATR(20). Trade WITH the gap: gap up -> LONG at the open; gap down -> SHORT at the open.
Exit at the same day's close (no stop, no swap).  7 markets x 2 sides = 14 systems (bar for 28).
Costs: costs.round_trip(market) per trade (Exness Standard spread; swap-free).
Periods: IS < 2014, OOS 2014-2019, HOLDOUT 2020+.
PASS (fixed): mean net > 0 in OOS AND HOLDOUT; > 0 at 2x cost post-2014; post-2014 t >= Sidak bar (28);
random-entry placebo (2000 runs, seed 134) p <= 0.01; neighbours (0.2 and 0.4 ATR) >= 70% pass the basic gates.
Research, not financial advice.      python3 oil-brain/smallwins/gap_follow.py
"""
import os, sys
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.dirname(HERE))
import costs
from turn_of_month import sidak_t
from gap_fade import MARKETS, ohlc, TH

SIDES = {"follow up-gap (long)": (1, "up"), "follow down-gap (short)": (-1, "down")}


def evaluate(d, side, which, cost, th=TH):
    from turn_of_month import tstat
    z = d.gap / d.atr
    flag = (z >= th) if which == "up" else (z <= -th)
    r = side * d.oc[flag] - cost; post = r[r.index >= "2014-01-01"]
    seg = lambda lo, hi: r[(r.index >= lo) & (r.index < hi)].mean() * 1e4
    row = dict(n_post=len(post), per_year=len(post) / 12.9, IS_bp=seg("1900", "2014-01-01"),
               OOS_bp=seg("2014-01-01", "2020-01-01"), HO_bp=seg("2020-01-01", "2100"), post_bp=post.mean() * 1e4,
               post2x_bp=(post.mean() - cost) * 1e4, t=tstat(post), win=float((post > 0).mean()),
               worst_pct=post.min() * 100 if len(post) else np.nan)
    row["basic"] = bool(row["OOS_bp"] > 0 and row["HO_bp"] > 0 and row["post2x_bp"] > 0)
    return row, post


def main():
    bar = sidak_t(28); rng = np.random.default_rng(134); rows = []
    print(f"14 systems, luck bar for 28 (fade + follow) t >= {bar:.2f}")
    for m in MARKETS:
        d = ohlc(m); cost = costs.round_trip(m); oc_post = d.oc[d.index >= "2014-01-01"].values
        for name, (side, which) in SIDES.items():
            row, post = evaluate(d, side, which, cost)
            row.update(market=m, rule=name, cost_bp=cost * 1e4, placebo_p=np.nan, neighbours=np.nan)
            if row["basic"] and row["t"] >= bar and len(post) > 10:
                sims = [side * rng.choice(oc_post, size=len(post), replace=False).mean() - cost for _ in range(2000)]
                row["placebo_p"] = float((np.array(sims) >= post.mean()).mean())
                row["neighbours"] = float(np.mean([evaluate(d, side, which, cost, th)[0]["basic"] for th in (0.2, 0.4)]))
            rows.append(row)
    out = pd.DataFrame(rows)
    out["PASS"] = out.basic & (out.t >= bar) & (out.placebo_p <= 0.01) & (out.neighbours >= 0.7)
    out.to_csv(os.path.join(HERE, "gap_follow_results.csv"), index=False)
    pd.set_option("display.width", 220)
    print(out[["market", "rule", "n_post", "per_year", "cost_bp", "IS_bp", "OOS_bp", "HO_bp", "post_bp", "post2x_bp",
               "t", "win", "worst_pct", "basic", "placebo_p", "neighbours", "PASS"]].round(2).to_string(index=False))
    print("\nPASS:", out[out.PASS][["market", "rule"]].values.tolist() or "none")


if __name__ == "__main__":
    main()

"""Pre-holiday effect (pre-registered 2026-11-30, before any run; new academic idea, small trades ~9 a year).
Academic: US stocks earn many times their normal daily return on the trading day BEFORE a market holiday (Ariel 1990
JF; Lakonishok & Smidt 1988; Kim & Park 1994 found it in the UK and Japan too). Later work says it weakened after
publication (Vergin & McGinnis 1999), so it is an open question whether it survives since 2014 on CFD costs.
Holidays are found from the data: a weekday on which SPY has no bar (NYSE closed). Day -1 = the last trading day before.
Markets (7): SPY, QQQ, IWM, DIA, USO, XLE, GLD. Long only, adjusted closes, Exness spread (costs.round_trip), swap-free.
Windows: H1 hold day -1 only (buy the close of day -2, sell the close of day -1)
         H2 hold day -1 and the first day after the holiday (sell at the close of +1)
  7 x 2 = 14 systems, luck bar Sidak 1% for 14.
Periods: IS < 2014, OOS 2014-2019, HOLDOUT 2020+.
PASS (fixed): mean net > 0 in OOS AND HOLDOUT; > 0 at 2x cost post-2014; post-2014 t >= Sidak bar; random-day placebo
(same number of trades post-2014, same hold, days not near a holiday, 2000 runs, seed 130) p <= 0.01; neighbour:
H1 shifted one day earlier (day -2) and H2 extended to +2 -> >= 70% pass the basic gates. Deflated Sharpe noted (E6).
Research, not financial advice.      python3 oil-brain/smallwins/pre_holiday.py
"""
import os, sys
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__)); OB = os.path.dirname(HERE)
sys.path.insert(0, OB); sys.path.insert(0, HERE)
import costs
from turn_of_month import sidak_t, tstat, closes

MARKETS = ["SPY", "QQQ", "IWM", "DIA", "USO", "XLE", "GLD"]
WINDOWS = {"H1 day before": (-1, -1), "H2 day before + after": (-1, 1)}
NEIGH = {"H1 day before": [(-2, -2)], "H2 day before + after": [(-1, 2)]}


def holiday_positions(cal):
    """Index positions i in cal such that a weekday holiday falls between cal[i] and cal[i+1]."""
    out = []
    for i in range(len(cal) - 1):
        gap = pd.bdate_range(cal[i] + pd.Timedelta(days=1), cal[i + 1] - pd.Timedelta(days=1))
        if len(gap): out.append(i)
    return out


def trades(c, hpos_dates, a, b):
    """a, b in trading-day offsets: -1 = day before the holiday, +1 = first day after. Entry at close before a."""
    idx = {d: k for k, d in enumerate(c.index)}; v = c.values; out, ent = [], []
    for d in hpos_dates:
        if d not in idx: continue
        k = idx[d]                                      # k = day -1
        s = k + (a + 1) if a < 0 else k + a              # first held day
        e = k + (b + 1) if b < 0 else k + b              # last held day
        if s - 1 < 0 or e >= len(v): continue
        out.append(v[e] / v[s - 1] - 1); ent.append(c.index[s - 1])
    return pd.Series(out, index=pd.DatetimeIndex(ent), dtype=float), e - s + 1 if out else 1


def evaluate(c, hd, a, b, cost):
    g, hold = trades(c, hd, a, b); r = g - cost; post = r[r.index >= "2014-01-01"]
    seg = lambda lo, hi: r[(r.index >= lo) & (r.index < hi)].mean() * 1e4
    row = dict(n_post=len(post), IS_bp=seg("1900", "2014-01-01"), OOS_bp=seg("2014-01-01", "2020-01-01"),
               HO_bp=seg("2020-01-01", "2100"), post_bp=post.mean() * 1e4, post2x_bp=(post.mean() - cost) * 1e4,
               t=tstat(post), win=float((post > 0).mean()))
    row["basic"] = bool(row["OOS_bp"] > 0 and row["HO_bp"] > 0 and row["post2x_bp"] > 0)
    return row, post, hold


def main():
    N = len(MARKETS) * len(WINDOWS); bar = sidak_t(N); rng = np.random.default_rng(130); rows = []
    cal = closes("SPY").index; hd = [cal[i] for i in holiday_positions(cal)]
    print(f"{N} systems, luck bar t >= {bar:.2f}; {len(hd)} holidays found ({sum(d >= pd.Timestamp('2014-01-01') for d in hd)} since 2014)")
    near = set()
    for d in hd:
        k = cal.get_loc(d); near.update(cal[max(0, k - 3):k + 4])
    for sym in MARKETS:
        c = closes(sym); cost = costs.round_trip(sym)
        for name, (a, b) in WINDOWS.items():
            row, post, hold = evaluate(c, hd, a, b, cost)
            row.update(sym=sym, window=name, cost_bp=cost * 1e4, placebo_p=np.nan, neighbours=np.nan)
            if row["basic"] and row["t"] >= bar:
                cp = c[c.index >= "2014-01-01"]; v = cp.values
                ok = [i for i in range(len(v) - hold) if cp.index[i + 1] not in near]
                sims = [np.mean([v[i + hold] / v[i] - 1 for i in rng.choice(ok, size=len(post), replace=False)]) - cost
                        for _ in range(2000)]
                row["placebo_p"] = float((np.array(sims) >= post.mean()).mean())
                row["neighbours"] = float(np.mean([evaluate(c, hd, x, y, cost)[0]["basic"] for x, y in NEIGH[name]]))
            rows.append(row)
    df = pd.DataFrame(rows)
    df["PASS"] = df.basic & (df.t >= bar) & (df.placebo_p <= 0.01) & (df.neighbours >= 0.7)
    df.to_csv(os.path.join(HERE, "pre_holiday_results.csv"), index=False)
    pd.set_option("display.width", 220)
    print(df.sort_values("t", ascending=False)[["sym", "window", "n_post", "cost_bp", "IS_bp", "OOS_bp", "HO_bp", "post_bp",
          "post2x_bp", "t", "win", "basic", "placebo_p", "neighbours", "PASS"]].round(2).to_string(index=False))
    print("\nPASS:", df[df.PASS][["sym", "window"]].values.tolist() or "none")


if __name__ == "__main__":
    main()

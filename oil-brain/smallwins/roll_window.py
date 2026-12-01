"""Oil "roll window" effect (pre-registered 2026-12-01, before any run; new academic idea, small regular trades).
Academic: big commodity index funds (GSCI, then USO) roll their front-month crude futures on fixed calendar days
(GSCI: 5th-9th business day of each month, the "Goldman roll"). Traders who know this sell the front contract ahead
of and during the roll, so the FRONT contract tends to lag the next ones in those days (Mou 2010 "Limits to arbitrage
and commodity index investment: front-running the Goldman roll"; Bessembinder et al. 2016 JFE "The costs of
liquidity provision": price pressure from USO rolls, reversed afterwards). Since 2014 the funds spread their rolls
and the effect may be arbitraged away; unknown whether it survives on CFD costs.
Instruments: USO (front-month WTI fund, close to Exness USOIL) and the spread USL - USO (USL holds 12 months
equally, so long USL / short USO = long "later months vs front"; USL from 2007-12; not on Exness, signal check only).
Windows by trading day of the month (+1 = first trading day), entry at the close before the window:
  P pre-roll  +1..+4
  R roll      +5..+9
  A after     +10..+14 (expected rebound of the front)
Trades: USO SHORT in P and R, USO LONG in A; SPREAD long (USL-USO) in P and R, short in A.
  3 windows x 2 instruments = 6 systems; luck bar Sidak 1% for 6.
Costs: USO = costs.round_trip("USO") (USOIL spread); spread = 2 x that (two legs). Swap-free account.
Periods by entry: IS < 2014, OOS 2014-2019, HOLDOUT 2020+.
PASS (fixed): mean net > 0 in OOS AND HOLDOUT; > 0 at 2x cost post-2014; post-2014 t >= Sidak bar; random-window
placebo (same number of trades post-2014, random entry days whose hold does not touch days +1..+14, same hold,
2000 runs, seed 131) p <= 0.01; neighbours (window shifted one day earlier and one day later) >= 70% pass the basic
gates. Deflated Sharpe noted (E6). Research, not financial advice.   python3 oil-brain/smallwins/roll_window.py
"""
import os, sys
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__)); OB = os.path.dirname(HERE)
sys.path.insert(0, OB); sys.path.insert(0, HERE)
import costs
from turn_of_month import sidak_t, tstat, closes, day_numbers

WINDOWS = {"P pre-roll +1..+4": (1, 4, -1), "R roll +5..+9": (5, 9, -1), "A after +10..+14": (10, 14, 1)}
# side above is for USO (short in P/R, long in A); the spread takes the opposite sign


def series(kind):
    u = closes("USO")
    if kind == "USO": return u
    l = closes("USL"); df = pd.concat([l, u], axis=1, keys=["l", "u"]).dropna()
    r = df.pct_change().fillna(0); return (1 + r.l - r.u).cumprod()      # daily-rebalanced long USL / short USO


def trades(c, a, b, side):
    pos, _ = day_numbers(c.index); v = c.values; out, idx = [], []
    for s in np.where(pos == a)[0]:
        e = s + (b - a)
        if s - 1 < 0 or e >= len(v) or pos[e] != b: continue
        out.append(side * (v[e] / v[s - 1] - 1)); idx.append(c.index[s - 1])
    return pd.Series(out, index=pd.DatetimeIndex(idx), dtype=float)


def evaluate(c, a, b, side, cost):
    r = trades(c, a, b, side) - cost; post = r[r.index >= "2014-01-01"]
    seg = lambda lo, hi: r[(r.index >= lo) & (r.index < hi)].mean() * 1e4
    row = dict(n_post=len(post), IS_bp=seg("1900", "2014-01-01"), OOS_bp=seg("2014-01-01", "2020-01-01"),
               HO_bp=seg("2020-01-01", "2100"), post_bp=post.mean() * 1e4, post2x_bp=(post.mean() - cost) * 1e4,
               t=tstat(post), win=float((post > 0).mean()))
    row["basic"] = bool(row["OOS_bp"] > 0 and row["HO_bp"] > 0 and row["post2x_bp"] > 0)
    return row, post


def main():
    N = 6; bar = sidak_t(N); rng = np.random.default_rng(131); rows = []
    print(f"{N} systems, luck bar t >= {bar:.2f}")
    for kind in ("USO", "SPREAD USL-USO"):
        c = series("USO" if kind == "USO" else "SPREAD"); base = costs.round_trip("USO")
        cost = base if kind == "USO" else 2 * base
        for name, (a, b, uso_side) in WINDOWS.items():
            side = uso_side if kind == "USO" else -uso_side
            row, post = evaluate(c, a, b, side, cost)
            row.update(inst=kind, window=name, side="long" if side > 0 else "short", cost_bp=cost * 1e4,
                       placebo_p=np.nan, neighbours=np.nan)
            if row["basic"] and row["t"] >= bar:
                cp = c[c.index >= "2014-01-01"]; v = cp.values; pos, _ = day_numbers(cp.index); hold = b - a + 1
                inwin = (pos >= 1) & (pos <= 14)
                ok = [i for i in range(len(v) - hold) if not inwin[i + 1:i + 1 + hold].any()]
                sims = [np.mean([side * (v[i + hold] / v[i] - 1) for i in rng.choice(ok, size=len(post), replace=False)]) - cost
                        for _ in range(2000)]
                row["placebo_p"] = float((np.array(sims) >= post.mean()).mean())
                row["neighbours"] = float(np.mean([evaluate(c, a + d, b + d, side, cost)[0]["basic"] for d in (-1, 1) if a + d >= 1]))
            rows.append(row)
    df = pd.DataFrame(rows)
    df["PASS"] = df.basic & (df.t >= bar) & (df.placebo_p <= 0.01) & (df.neighbours >= 0.7)
    df.to_csv(os.path.join(HERE, "roll_window_results.csv"), index=False)
    pd.set_option("display.width", 220)
    print(df[["inst", "window", "side", "n_post", "cost_bp", "IS_bp", "OOS_bp", "HO_bp", "post_bp", "post2x_bp", "t",
              "win", "basic", "placebo_p", "neighbours", "PASS"]].round(2).to_string(index=False))
    print("\nPASS:", df[df.PASS][["inst", "window"]].values.tolist() or "none")


if __name__ == "__main__":
    main()

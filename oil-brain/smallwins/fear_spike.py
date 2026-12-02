"""Fear-index spike rebound (pre-registered 2026-12-02, before any run; new academic idea, short trades).
Academic: a sharp one-day jump in implied volatility marks forced / panic selling, and the market tends to bounce
over the next days (Copeland & Copeland 1999 "Market timing: style and size rotation using the VIX"; Giot 2005
"Relationships between implied volatility indexes and stock index returns": high and rising VIX -> positive forward
returns; Whaley 2000 "the investor fear gauge"). For oil, OVX is the crude-oil fear gauge (CBOE, from 2007).
Unknown whether a one-day spike gives a usable short-term bounce on CFD costs since 2014, and whether it works in oil.
Pairs (fear index -> market traded LONG): ^OVX -> USO (Exness USOIL), ^VIX -> SPY (US500), ^VIX -> QQQ (USTEC).
Signal: the fear index closes >= 15% above its previous close. Entry at the market's close that day, exit at the
close H trading days later, H in {1, 3, 5}. Non-overlapping (no new entry while a trade is open).
  3 pairs x 3 holds = 9 systems; luck bar Sidak 1% for 9.
Costs: costs.round_trip(market) per trade (Exness Standard spread; swap-free).
Periods by entry: IS < 2014, OOS 2014-2019, HOLDOUT 2020+.
PASS (fixed): mean net > 0 in OOS AND HOLDOUT; > 0 at 2x cost post-2014; post-2014 t >= Sidak bar; random-entry
placebo (same number of entries post-2014, random days, same hold, 2000 runs, seed 132) p <= 0.01; neighbours
(threshold 10% and 20%, same hold) >= 70% pass the basic gates. Deflated Sharpe noted (E6).
Known risk: a spike can be the start of a crash (2008, 2020); report the worst trade.
Research, not financial advice.      python3 oil-brain/smallwins/fear_spike.py
"""
import os, sys
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__)); OB = os.path.dirname(HERE)
sys.path.insert(0, OB); sys.path.insert(0, HERE)
import costs
from turn_of_month import sidak_t, tstat, closes

PAIRS = [("^OVX", "USO"), ("^VIX", "SPY"), ("^VIX", "QQQ")]
HOLDS = [1, 3, 5]
TH = 0.15


def frame(fear, mkt):
    df = pd.concat([closes(fear), closes(mkt)], axis=1, keys=["f", "m"], sort=True).dropna()
    df["jump"] = df.f / df.f.shift(1) - 1
    return df.dropna()


def run(df, flags, hold, cost):
    v = df.m.values; out, idx, i, n = [], [], 0, len(df)
    while i < n - hold:
        if flags[i]:
            out.append(v[i + hold] / v[i] - 1 - cost); idx.append(df.index[i]); i += hold
        else:
            i += 1
    return pd.Series(out, index=pd.DatetimeIndex(idx), dtype=float)


def evaluate(df, hold, cost, th=TH):
    flags = (df.jump >= th).values; r = run(df, flags, hold, cost); post = r[r.index >= "2014-01-01"]
    seg = lambda lo, hi: r[(r.index >= lo) & (r.index < hi)].mean() * 1e4
    row = dict(n_post=len(post), per_year=len(post) / 12.9, IS_bp=seg("1900", "2014-01-01"),
               OOS_bp=seg("2014-01-01", "2020-01-01"), HO_bp=seg("2020-01-01", "2100"), post_bp=post.mean() * 1e4,
               post2x_bp=(post.mean() - cost) * 1e4, t=tstat(post), win=float((post > 0).mean()),
               worst_pct=post.min() * 100 if len(post) else np.nan)
    row["basic"] = bool(row["OOS_bp"] > 0 and row["HO_bp"] > 0 and row["post2x_bp"] > 0)
    return row, post


def main():
    N = len(PAIRS) * len(HOLDS); bar = sidak_t(N); rng = np.random.default_rng(132); rows = []
    print(f"{N} systems, luck bar t >= {bar:.2f}")
    for fear, mkt in PAIRS:
        df = frame(fear, mkt); cost = costs.round_trip(mkt); dp = df[df.index >= "2014-01-01"]
        for h in HOLDS:
            row, post = evaluate(df, h, cost)
            row.update(pair=f"{fear}->{mkt}", hold=h, cost_bp=cost * 1e4, placebo_p=np.nan, neighbours=np.nan)
            if row["basic"] and row["t"] >= bar and len(post) > 10:
                sims = []
                for _ in range(2000):
                    fl = np.zeros(len(dp), bool); fl[rng.choice(len(dp) - h, size=len(post), replace=False)] = True
                    sims.append(run(dp, fl, h, cost).mean())
                row["placebo_p"] = float((np.array(sims) >= post.mean()).mean())
                row["neighbours"] = float(np.mean([evaluate(df, h, cost, th)[0]["basic"] for th in (0.10, 0.20)]))
            rows.append(row)
    out = pd.DataFrame(rows)
    out["PASS"] = out.basic & (out.t >= bar) & (out.placebo_p <= 0.01) & (out.neighbours >= 0.7)
    out.to_csv(os.path.join(HERE, "fear_spike_results.csv"), index=False)
    pd.set_option("display.width", 220)
    print(out[["pair", "hold", "n_post", "per_year", "cost_bp", "IS_bp", "OOS_bp", "HO_bp", "post_bp", "post2x_bp", "t",
               "win", "worst_pct", "basic", "placebo_p", "neighbours", "PASS"]].round(2).to_string(index=False))
    print("\nPASS:", out[out.PASS][["pair", "hold"]].values.tolist() or "none")


if __name__ == "__main__":
    main()

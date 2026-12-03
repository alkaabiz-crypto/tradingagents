"""Opening-gap fade (pre-registered 2026-12-03, before any run; new academic idea, small same-day trades).
Academic: overnight moves partly reverse during the next trading session (Branch & Ma 2012 "Overnight return, the
invisible half of the market"; Berkman, Koch, Tuttle & Zhang 2012 JFQA "Paying attention: overnight returns and the
hidden cost of buying at the open": retail buying at the open pushes prices up, which reverses intraday; Lou, Polk &
Skouras 2019 JFE "A tug of war: overnight versus intraday expected returns"). LORE: "gaps get filled".
Unknown whether the fade pays on CFD spread costs since 2014, and whether it works in oil.
Markets (daily OHLC, Yahoo, auto-adjusted): USO, XLE, GLD, SLV, SPY, QQQ, IWM.
Gap = open / previous close - 1, measured in units of ATR(20) of the previous days (ATR as a fraction of price).
Signal: |gap| >= 0.3 ATR. Trade AGAINST the gap: gap up -> SHORT at the open; gap down -> LONG at the open.
Exit at the same day's close (no stop, no swap: same-day trade).
  7 markets x 2 sides (fade up-gaps, fade down-gaps) = 14 systems; luck bar Sidak 1% for 14.
Costs: costs.round_trip(market) per trade (Exness Standard spread; swap-free).
Periods by trade date: IS < 2014, OOS 2014-2019, HOLDOUT 2020+.
PASS (fixed): mean net > 0 in OOS AND HOLDOUT; > 0 at 2x cost post-2014; post-2014 t >= Sidak bar; random-entry
placebo (same number of trades post-2014 on random days, same side, open->close, 2000 runs, seed 133) p <= 0.01;
neighbours (threshold 0.2 and 0.4 ATR, same side) >= 70% pass the basic gates. Deflated Sharpe noted (E6).
Caveat: Exness CFDs on indexes/oil/metals trade nearly 24h, so the "open" is the US cash-session open (16:30 server
time); the fill there is close to, but not exactly, Yahoo's open. Research, not financial advice.
    python3 oil-brain/smallwins/gap_fade.py
"""
import os, sys
import numpy as np, pandas as pd, yfinance as yf

HERE = os.path.dirname(os.path.abspath(__file__)); OB = os.path.dirname(HERE)
sys.path.insert(0, OB); sys.path.insert(0, HERE)
import costs
from turn_of_month import sidak_t, tstat

MARKETS = ["USO", "XLE", "GLD", "SLV", "SPY", "QQQ", "IWM"]
SIDES = {"fade up-gap (short)": -1, "fade down-gap (long)": 1}
TH = 0.3


def ohlc(sym):
    d = yf.Ticker(sym).history(period="max", auto_adjust=True)[["Open", "High", "Low", "Close"]].dropna()
    d.index = pd.DatetimeIndex(d.index.date)
    pc = d.Close.shift(1)
    tr = pd.concat([d.High - d.Low, (d.High - pc).abs(), (d.Low - pc).abs()], axis=1).max(axis=1) / pc
    d["atr"] = tr.rolling(20).mean().shift(1)
    d["gap"] = d.Open / pc - 1
    d["oc"] = d.Close / d.Open - 1
    return d.dropna()


def evaluate(d, side, cost, th=TH):
    z = d.gap / d.atr
    flag = (z >= th) if side < 0 else (z <= -th)
    r = side * d.oc[flag] - cost; post = r[r.index >= "2014-01-01"]
    seg = lambda lo, hi: r[(r.index >= lo) & (r.index < hi)].mean() * 1e4
    row = dict(n_post=len(post), per_year=len(post) / 12.9, IS_bp=seg("1900", "2014-01-01"),
               OOS_bp=seg("2014-01-01", "2020-01-01"), HO_bp=seg("2020-01-01", "2100"), post_bp=post.mean() * 1e4,
               post2x_bp=(post.mean() - cost) * 1e4, t=tstat(post), win=float((post > 0).mean()),
               worst_pct=post.min() * 100 if len(post) else np.nan)
    row["basic"] = bool(row["OOS_bp"] > 0 and row["HO_bp"] > 0 and row["post2x_bp"] > 0)
    return row, post


def main():
    N = len(MARKETS) * len(SIDES); bar = sidak_t(N); rng = np.random.default_rng(133); rows = []
    print(f"{N} systems, luck bar t >= {bar:.2f}")
    for m in MARKETS:
        d = ohlc(m); cost = costs.round_trip(m); oc_post = d.oc[d.index >= "2014-01-01"].values
        for name, side in SIDES.items():
            row, post = evaluate(d, side, cost)
            row.update(market=m, rule=name, cost_bp=cost * 1e4, placebo_p=np.nan, neighbours=np.nan)
            if row["basic"] and row["t"] >= bar and len(post) > 10:
                sims = [side * rng.choice(oc_post, size=len(post), replace=False).mean() - cost for _ in range(2000)]
                row["placebo_p"] = float((np.array(sims) >= post.mean()).mean())
                row["neighbours"] = float(np.mean([evaluate(d, side, cost, th)[0]["basic"] for th in (0.2, 0.4)]))
            rows.append(row)
    out = pd.DataFrame(rows)
    out["PASS"] = out.basic & (out.t >= bar) & (out.placebo_p <= 0.01) & (out.neighbours >= 0.7)
    out.to_csv(os.path.join(HERE, "gap_fade_results.csv"), index=False)
    pd.set_option("display.width", 220)
    print(out[["market", "rule", "n_post", "per_year", "cost_bp", "IS_bp", "OOS_bp", "HO_bp", "post_bp", "post2x_bp",
               "t", "win", "worst_pct", "basic", "placebo_p", "neighbours", "PASS"]].round(2).to_string(index=False))
    print("\nPASS:", out[out.PASS][["market", "rule"]].values.tolist() or "none")


if __name__ == "__main__":
    main()

"""Day-of-week effect in crypto (pre-registered 2026-12-07, before any run; academic idea, small 1-day trades).
Academic: Caporale & Plastun 2019 (Finance Research Letters) "The day of the week effect in the cryptocurrency
market": BTC returns higher on Mondays (2013-2017); Aharon & Qadan 2019; later papers find the effect unstable.
Crypto trades 7 days a week (Exness BTCUSD/ETHUSD too), so all 7 days are tradeable.
Coins (Yahoo daily, UTC midnight closes): BTC-USD, ETH-USD.
Trade: hold one day, close(prev day) -> close(day D), D in Mon..Sun (the UTC day whose return is taken).
Direction chosen ONLY from in-sample: long if the IS mean > 0, else short; then frozen.
  2 coins x 7 days = 14 systems; luck bar Sidak 1% for 14.  (snooping note: the stock weekday test ran 2026-12-05
  and found nothing; crypto was not looked at.)
Costs: costs.round_trip(coin) per trade (Exness Standard spread; swap-free).
Periods (crypto has short history): IS < 2019, OOS 2019-2022, HOLDOUT 2023+. "post" = 2019+.
PASS (fixed): mean net > 0 in OOS AND HOLDOUT; > 0 at 2x cost post-2019; post t >= Sidak bar; random-day placebo
(same count post-2019, same side, 2000 runs, seed 138) p <= 0.01; neighbours (the same day's return measured to
12:00 UTC is not available daily, so: the same weekday on the OTHER coin, same side) must pass the basic gates.
Deflated Sharpe noted (E6). Research, not financial advice.      python3 oil-brain/smallwins/crypto_weekday.py
"""
import os, sys
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__)); OB = os.path.dirname(HERE)
sys.path.insert(0, OB); sys.path.insert(0, HERE)
import costs
from turn_of_month import sidak_t, tstat, closes

COINS = ["BTC-USD", "ETH-USD"]
DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
IS_END, HO_START = "2019-01-01", "2023-01-01"


def evaluate(r, side, cost):
    r = side * r - cost; post = r[r.index >= IS_END]
    seg = lambda lo, hi: r[(r.index >= lo) & (r.index < hi)].mean() * 1e4
    row = dict(n_post=len(post), IS_bp=seg("1900", IS_END), OOS_bp=seg(IS_END, HO_START), HO_bp=seg(HO_START, "2100"),
               post_bp=post.mean() * 1e4, post2x_bp=(post.mean() - cost) * 1e4, t=tstat(post),
               win=float((post > 0).mean()), worst_pct=post.min() * 100)
    row["basic"] = bool(row["OOS_bp"] > 0 and row["HO_bp"] > 0 and row["post2x_bp"] > 0)
    return row, post


def main():
    N = len(COINS) * len(DAYS); bar = sidak_t(N); rng = np.random.default_rng(138); rows = []
    print(f"{N} systems, luck bar t >= {bar:.2f}")
    R = {c: closes(c).pct_change().dropna() for c in COINS}
    for c in COINS:
        cost = costs.round_trip(c); allpost = R[c][R[c].index >= IS_END].values
        other = [o for o in COINS if o != c][0]
        for k, day in enumerate(DAYS):
            on = lambda s: s[s.index.day_of_week == k]
            r = on(R[c]); side = 1 if r[r.index < IS_END].mean() > 0 else -1
            row, post = evaluate(r, side, cost)
            row.update(coin=c, day=day, side="long" if side > 0 else "short", cost_bp=cost * 1e4,
                       placebo_p=np.nan, neighbours=np.nan)
            if row["basic"] and row["t"] >= bar:
                sims = [side * rng.choice(allpost, size=len(post), replace=False).mean() - cost for _ in range(2000)]
                row["placebo_p"] = float((np.array(sims) >= post.mean()).mean())
                row["neighbours"] = float(evaluate(on(R[other]), side, costs.round_trip(other))[0]["basic"])
            rows.append(row)
    out = pd.DataFrame(rows)
    out["PASS"] = out.basic & (out.t >= bar) & (out.placebo_p <= 0.01) & (out.neighbours >= 0.7)
    out.to_csv(os.path.join(HERE, "crypto_weekday_results.csv"), index=False)
    pd.set_option("display.width", 220)
    print(out[["coin", "day", "side", "n_post", "cost_bp", "IS_bp", "OOS_bp", "HO_bp", "post_bp", "post2x_bp", "t",
               "win", "worst_pct", "basic", "placebo_p", "neighbours", "PASS"]].round(2).to_string(index=False))
    print("\nPASS:", out[out.PASS][["coin", "day", "side"]].values.tolist() or "none")


if __name__ == "__main__":
    main()

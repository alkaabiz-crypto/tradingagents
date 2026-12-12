"""Option-expiration week effect, oil first (pre-registered 2026-12-12, before any run; academic idea, short trades).
Academic: Stivers & Sun 2013 (Journal of Banking & Finance) "Returns and option activity over the option-expiration
week for S&P 100 stocks": stock returns are unusually HIGH in the week that ends with the monthly option expiry
(the THIRD FRIDAY of the month), linked to option-hedge unwinding. LORE: traders also call opex Friday itself special.
Approximation (stated up front): expiry = third Friday of each month in the trading calendar; when that Friday is a
holiday (e.g. Good Friday) the month is skipped (only dilutes an effect).
Markets (Yahoo daily, auto-adjusted): USO, XLE, GLD, SLV, SPY, QQQ, IWM (gap_fade.MARKETS).
Systems: (W) hold the whole opex week: buy the close
  5 trading days before expiry Friday, sell at the expiry-Friday close (5-day hold);
  (F) hold only the expiry Friday, close->close (1 day).
  Direction from in-sample only (< 2014: long if IS mean > 0, else short), then frozen.
  7 markets x 2 = 14 systems; luck bar Sidak 1% for 14.
Costs: costs.round_trip(market) per trade (Exness Standard spread; swap-free).
Periods by expiry date: IS < 2014, OOS 2014-2019, HOLDOUT 2020+.
PASS (fixed): mean net > 0 in OOS AND HOLDOUT; > 0 at 2x cost post-2014; post-2014 t >= Sidak bar; random-window
placebo (same count post-2014 drawn from all same-length close->close windows, same side, 2000 runs, seed 141)
p <= 0.01; neighbour check -> W: the 4-day hold (Monday close to Friday close) must pass "basic";
F: the expiry Friday's open->close leg must pass "basic". The week AFTER expiry is reported as a contrast.
Deflated Sharpe noted (E6). Research, not financial advice.      python3 oil-brain/smallwins/opex_week.py
"""
import os, sys
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__)); OB = os.path.dirname(HERE)
sys.path.insert(0, OB); sys.path.insert(0, HERE)
import costs
from turn_of_month import sidak_t
from gap_fade import MARKETS, ohlc
from jobs_day import nth_friday, evaluate


def window(close, exp_idx, back, fwd=0):
    """Return from close `back` trading days before (expiry + fwd) to the close at (expiry + fwd), dated at expiry."""
    pos = close.index.get_indexer(exp_idx) + fwd
    ok = (pos - back >= 0) & (pos < len(close))
    r = close.values[pos[ok]] / close.values[pos[ok] - back] - 1
    return pd.Series(r, index=exp_idx[ok])


def main():
    N = len(MARKETS) * 2; bar = sidak_t(N); rng = np.random.default_rng(141); rows = []
    print(f"{N} systems, luck bar t >= {bar:.2f}  (expiry = third Friday of the month)")
    for m in MARKETS:
        d = ohlc(m); cost = costs.round_trip(m); c = d.Close.dropna()
        ex = nth_friday(c.index, 3)
        for k, hold in (("W", 5), ("F", 1)):
            r = window(c, ex, hold); side = 1 if r[r.index < "2014-01-01"].mean() > 0 else -1
            row, post = evaluate(r, side, cost)
            row.update(market=m, sys=k, side="long" if side > 0 else "short", cost_bp=cost * 1e4,
                       placebo_p=np.nan, neighbours=np.nan,
                       after_bp=evaluate(window(c, ex, hold, fwd=5 if k == "W" else 1), side, cost)[0]["post_bp"])
            if row["basic"] and row["t"] >= bar:
                allw = (c / c.shift(hold) - 1).dropna(); allw = allw[allw.index >= "2014-01-01"].values
                sims = [side * rng.choice(allw, size=len(post), replace=False).mean() - cost for _ in range(2000)]
                row["placebo_p"] = float((np.array(sims) >= post.mean()).mean())
                nb = window(c, ex, 4) if k == "W" else d.oc.reindex(ex)
                row["neighbours"] = float(evaluate(nb, side, cost)[0]["basic"])
            rows.append(row)
    out = pd.DataFrame(rows)
    out["PASS"] = out.basic & (out.t >= bar) & (out.placebo_p <= 0.01) & (out.neighbours >= 0.7)
    out.to_csv(os.path.join(HERE, "opex_week_results.csv"), index=False)
    pd.set_option("display.width", 230)
    print(out[["market", "sys", "side", "n_post", "cost_bp", "IS_bp", "OOS_bp", "HO_bp", "post_bp", "post2x_bp", "t",
               "win", "worst_pct", "after_bp", "basic", "placebo_p", "neighbours", "PASS"]].round(2).to_string(index=False))
    print("\nPASS:", out[out.PASS][["market", "sys", "side"]].values.tolist() or "none")


if __name__ == "__main__":
    main()

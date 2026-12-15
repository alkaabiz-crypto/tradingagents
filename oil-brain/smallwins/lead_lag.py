"""Cross-market lead-lag, oil first (pre-registered 2026-12-15, before any run; academic idea, 1-day trades).
Academic: Driesprong, Jacobsen & Maat 2008 (Journal of Financial Economics) "Striking oil: another puzzle?" (oil moves
predict stock returns with a lag), and the gradual-information-diffusion literature (Hong, Torous & Valkanov 2007,
JFE "Do industries lead stock markets?"); LORE: "the dollar leads oil", "bonds lead stocks", "gold leads silver".
Signal: the LEADER's close->close return today is a big move, |return| > 1.0 x its 60-day standard deviation
  (known at the close). Trade the FOLLOWER from today's close to tomorrow's close.
  Direction = sign(leader move) x frozen side, where the side (+1 follow, -1 fade) is set in-sample only (< 2014).
  Up-moves and down-moves are separate systems (a market can follow up-moves but not down-moves).
Pairs (leader -> follower): DX-Y.NYB -> USO, SPY -> USO, XLE -> USO, USO -> XLE, USO -> SPY, TLT -> SPY, GLD -> SLV.
  7 pairs x 2 (up / down) = 14 systems; luck bar Sidak 1% for 14.
Costs: costs.round_trip(follower) per trade (Exness Standard spread; swap-free). Same-day dates only (both markets
  traded that day; the dollar index trades longer hours, so its close leads slightly - stated up front).
Periods by signal date: IS < 2014, OOS 2014-2019, HOLDOUT 2020+.
PASS (fixed): mean net > 0 in OOS AND HOLDOUT; > 0 at 2x cost post-2014; post-2014 t >= Sidak bar; random-day placebo
(same count post-2014 drawn from all follower next-day returns, with the same random sign mix as the signals, 2000 runs,
seed 144) p <= 0.01; neighbour check -> the 1.5 sd threshold must pass "basic".
Deflated Sharpe noted (E6). Research, not financial advice.      python3 oil-brain/smallwins/lead_lag.py
"""
import os, sys
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__)); OB = os.path.dirname(HERE)
sys.path.insert(0, OB); sys.path.insert(0, HERE)
import costs
from turn_of_month import sidak_t
from gap_fade import ohlc
from jobs_day import evaluate

PAIRS = [("DX-Y.NYB", "USO"), ("SPY", "USO"), ("XLE", "USO"), ("USO", "XLE"), ("USO", "SPY"), ("TLT", "SPY"), ("GLD", "SLV")]


def signals(lead_r, fol_next, k, direction):
    z = lead_r / lead_r.rolling(60).std().shift(1)
    hit = (z > k) if direction == "up" else (z < -k)
    return fol_next[hit.reindex(fol_next.index).fillna(False)].dropna()


def main():
    N = len(PAIRS) * 2; bar = sidak_t(N); rng = np.random.default_rng(144); rows = []; cache = {}
    get = lambda s: cache.setdefault(s, ohlc(s).Close)
    print(f"{N} systems, luck bar t >= {bar:.2f}  (leader |move| > 1 sd -> trade follower next day)")
    for lead, fol in PAIRS:
        both = pd.concat([get(lead), get(fol)], axis=1, keys=["L", "F"]).dropna()
        lr = both.L.pct_change(); fnext = both.F.shift(-1) / both.F - 1
        cost = costs.round_trip(fol); allpost = fnext[fnext.index >= "2014-01-01"].dropna().values
        for dirn in ("up", "down"):
            sgn = 1 if dirn == "up" else -1
            r = sgn * signals(lr, fnext, 1.0, dirn)  # +ve = follower moved the leader's way
            side = 1 if r[r.index < "2014-01-01"].mean() > 0 else -1
            row, post = evaluate(r, side, cost)
            row.update(pair=f"{lead}->{fol}", move=dirn, side="follow" if side > 0 else "fade", cost_bp=cost * 1e4,
                       placebo_p=np.nan, neighbours=np.nan)
            if row["basic"] and row["t"] >= bar:
                sims = [side * sgn * rng.choice(allpost, size=len(post), replace=False).mean() - cost for _ in range(2000)]
                row["placebo_p"] = float((np.array(sims) >= post.mean()).mean())
                row["neighbours"] = float(evaluate(sgn * signals(lr, fnext, 1.5, dirn), side, cost)[0]["basic"])
            rows.append(row)
    out = pd.DataFrame(rows)
    out["PASS"] = out.basic & (out.t >= bar) & (out.placebo_p <= 0.01) & (out.neighbours >= 0.7)
    out.to_csv(os.path.join(HERE, "lead_lag_results.csv"), index=False)
    pd.set_option("display.width", 230)
    print(out[["pair", "move", "side", "n_post", "cost_bp", "IS_bp", "OOS_bp", "HO_bp", "post_bp", "post2x_bp", "t",
               "win", "worst_pct", "basic", "placebo_p", "neighbours", "PASS"]].round(2).to_string(index=False))
    print("\nPASS:", out[out.PASS][["pair", "move", "side"]].values.tolist() or "none")


if __name__ == "__main__":
    main()

# Walk-forward of the whole selection process: on 2012-19 only, keep grid settings that pass the in-sample checks
# (profit>0, drop<=300, >=10 trades, win>=60%, beat coin-flip and random-day mean+2sd, profitable at 2x costs),
# rank by 2012-19 profit, then test the top 5 on 2020-26 (same checks).
import pandas as pd, numpy as np, sys, stocks, dlib
from multiprocessing import Pool
GA = pd.read_csv('res/grid_all.csv')  # run summary.py first (merges stocks.py grids)
def chk(sig, c, f, a, b):
    r = dlib.R(sig, c, f, a, b); cb, rb = stocks.baselines(sig, c, f, a, b); r2 = dlib.R(sig, c, f, a, b, cm=2.0)[0]
    return r, bool(stocks.basic(r) and r[0] > cb and r[0] > rb and r2 > 0), cb, rb
def run(t):
    stocks.load(t); g = GA[GA.ticker == t]; g = g[g.wfin_basic].sort_values('wfin_pnl', ascending=False); out = []
    for _, x in g.iterrows():
        c = stocks.gcfg(x['step'], x['tp'], x['stop'], int(x['ne']), x['exit'])
        r, ok, _, _ = chk(x['sig'], c, x['filt'], *stocks.WF_IN)
        if not ok: continue
        ro, oko, cb, rb = chk(x['sig'], c, x['filt'], *stocks.WF_OUT)
        out.append(dict(ticker=t, rank=len(out) + 1, setting=f"{x['sig']} {x['filt']} step{x['step']} tp{x['tp']} stop{x['stop']} ne{int(x['ne'])} {x['exit']}",
                        in_pnl=round(r[0]), in_dd=round(r[1]), in_n=r[2], out_pnl=round(ro[0]), out_dd=round(ro[1]), out_n=ro[2], out_win=round(ro[3] / max(ro[2], 1), 3),
                        out_coin_m2sd=round(cb), out_rand_m2sd=round(rb), out_pass=oko))
        if len(out) == 5: break
    return pd.DataFrame(out)
if __name__ == '__main__':
    T = sys.argv[1:]
    with Pool(3) as p: O = pd.concat(p.map(run, T))
    O.to_csv('res/walkforward_full.csv', index=False); print(O.to_string())

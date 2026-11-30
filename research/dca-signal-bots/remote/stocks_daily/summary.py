# Collect passers, yearly tables and walk-forward into res/*.csv and print the tables used in RESULTS.md.
import pandas as pd, glob, os
T0 = 'AAPL MSFT NVDA AMZN GOOGL META TSLA NFLX AMD JPM AVGO COST LLY V XOM'.split()
if os.path.exists('res/grid_AAPL.csv'):  # merge stocks.py per-ticker grids into one rounded file
    G = pd.concat([pd.read_csv(f'res/grid_{t}.csv') for t in T0])
    for c in G.columns:
        if c.endswith(('_pnl', '_dd', '_ddlow')): G[c] = G[c].round(0).astype(int)
        if c.endswith('_win'): G[c] = G[c].round(3)
    G.to_csv('res/grid_all.csv', index=False); [os.remove(f'res/grid_{t}.csv') for t in T0]
GA = pd.read_csv('res/grid_all.csv')
T = 'AAPL MSFT NVDA AMZN GOOGL META TSLA NFLX AMD JPM AVGO COST LLY V XOM'.split()
R = pd.concat([pd.read_csv(f'res/rules_{t}.csv') for t in T]); G = pd.concat([pd.read_csv(f'res/gridpass_{t}.csv') for t in T])
A = pd.concat([R, G]); P = A[A.PASS].copy(); P.to_csv('res/passers.csv', index=False)
R.to_csv('res/rules_all.csv', index=False)
cnt = pd.DataFrame({t: dict(rules_pass=int(R[R.ticker == t].PASS.sum()), grid_basic_both=int((G.ticker == t).sum()), grid_pass=int(G[G.ticker == t].PASS.sum())) for t in T}).T
print(cnt.to_string())
yc = [c for c in P.columns if c.startswith('y20')]
print(P[['ticker', 'bot', 'cfg', 'pre_pnl', 'pre_dd', 'pre_ddlow', 'pre_n', 'pre_win', 'post_pnl', 'post_dd', 'post_ddlow', 'post_n', 'post_win', 'pre_2xcost', 'post_2xcost', 'pre_coin_m2sd', 'pre_rand_m2sd', 'post_coin_m2sd', 'post_rand_m2sd', 'neigh']].to_csv(index=False))
print(P[['ticker', 'bot'] + yc].to_csv(index=False))
# walk-forward: per ticker, top-5 picks on 2012-19 (profit>0, drop<=300, >=10 trades, win>=60%), tested 2020-26
W = []
for t in T:
    g = GA[GA.ticker == t]; top = g[g.wfin_basic].sort_values('wfin_pnl', ascending=False).head(5)
    W.append(dict(ticker=t, picks=len(top), out_profitable=int((top.wfout_pnl > 0).sum()), out_ok=int(top.wfout_basic.sum()),
                  out_min=round(top.wfout_pnl.min()) if len(top) else None, out_max=round(top.wfout_pnl.max()) if len(top) else None,
                  out_maxdd=round(top.wfout_dd.max()) if len(top) else None, top1=' '.join(str(top.iloc[0][k]) for k in ['sig', 'filt', 'step', 'tp', 'stop', 'ne', 'exit']) if len(top) else '',
                  top1_in=f"{top.iloc[0].wfin_pnl:.0f}/{top.iloc[0].wfin_dd:.0f}" if len(top) else '', top1_out=f"{top.iloc[0].wfout_pnl:.0f}/{top.iloc[0].wfout_dd:.0f} n{top.iloc[0].wfout_n:.0f} w{top.iloc[0].wfout_win:.0%}" if len(top) else ''))
W = pd.DataFrame(W); W.to_csv('res/walkforward.csv', index=False); print(W.to_string())
# each grid passer's own 2012-19 rank and 2020-26 result
rows = []
for t in P.ticker.unique():
    g = GA[GA.ticker == t]; gb = g[g.wfin_basic].sort_values('wfin_pnl', ascending=False).reset_index(drop=True)
    for _, p in P[(P.ticker == t) & P.bot.str.startswith('grid')].iterrows():
        _, s, f, st, tp, sp, ne, ex = p.bot.split()
        q = (gb.sig == s) & (gb.filt == f) & (gb.step == float(st[4:])) & (gb.tp == float(tp[2:])) & (gb.stop == float(sp[4:])) & (gb['ne'] == int(ne[2:])) & (gb.exit == ex)
        i = gb.index[q]; r = gb.loc[i[0]] if len(i) else None
        rows.append(dict(ticker=t, bot=p.bot, rank_2012_19=(int(i[0]) + 1) if len(i) else 'not pickable', of=len(gb),
                         in_2012_19=f"{r.wfin_pnl:.0f}/{r.wfin_dd:.0f}" if r is not None else '', out_2020_26=f"{r.wfout_pnl:.0f}/{r.wfout_dd:.0f} n{r.wfout_n:.0f} w{r.wfout_win:.0%}" if r is not None else ''))
X = pd.DataFrame(rows); X.to_csv('res/walkforward_passers.csv', index=False); print(X.to_string())

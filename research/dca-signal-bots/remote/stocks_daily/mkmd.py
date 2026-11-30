# Build RESULTS.md tables from res/*.csv.
import pandas as pd
def md(df):
    df = df.fillna('').map(str); return '\n'.join(['| ' + ' | '.join(df.columns) + ' |', '|' + '---|' * len(df.columns)] + ['| ' + ' | '.join(r) + ' |' for r in df.values])
A = pd.read_csv('res/audit.csv')[['ticker', 'overlap', 'overlap_start', 'corr0', 'corr_m1', 'max_level_dev', 'days_ret_diff_gt5pct', 'split_dates', 'split_jumps', 'PASS']]
V0 = pd.read_csv('res/validate_us500_tpmode0.csv'); V1 = pd.read_csv('res/validate_us500_tpmode1.csv')
V = V0[V0.bars == 'session'][['bot', 'minute_2014_23', 'daily_2014_23', 'minute_2024', 'daily_2024']].copy()
for nm, src in (('full-session bars', V0[V0.bars == 'full']), ('Yahoo ^GSPC', V0[V0.bars == 'yahoo']), ('no TP on add day', V1[V1.bars == 'session'])):
    V[nm + ' 2014-23'] = src.daily_2014_23.values; V[nm + ' 2024+'] = src.daily_2024.values
R = pd.read_csv('res/rules_all.csv')
R['pre'] = R.apply(lambda r: f"{r.pre_pnl}/{r.pre_dd} n{r.pre_n} w{r.pre_win:.0%}", axis=1); R['post'] = R.apply(lambda r: f"{r.post_pnl}/{r.post_dd} n{r.post_n} w{r.post_win:.0%}", axis=1)
RP = R.pivot(index='ticker', columns='bot', values='PASS').astype(int)
P = pd.read_csv('res/passers.csv'); WP = pd.read_csv('res/walkforward_passers.csv')
P = P.merge(WP[['bot', 'ticker', 'rank_2012_19', 'out_2020_26']], on=['ticker', 'bot'], how='left')
P['setting'] = P.apply(lambda r: r.bot if r.bot.startswith('grid') else f"{r.bot} {r.sig} {r.filt} {r.cfg}", axis=1)
PT = P[['ticker', 'setting', 'pre_pnl', 'pre_dd', 'pre_ddlow', 'pre_n', 'pre_win', 'post_pnl', 'post_dd', 'post_ddlow', 'post_n', 'post_win', 'pre_2xcost', 'post_2xcost', 'neigh', 'rank_2012_19', 'out_2020_26']].copy()
PT['pre_win'] = (PT.pre_win * 100).round().astype(int); PT['post_win'] = (PT.post_win * 100).round().astype(int)
yc = [c for c in P.columns if c.startswith('y20')]; Y = P[['ticker', 'setting'] + yc].rename(columns={c: c[3:] for c in yc})
W = pd.read_csv('res/walkforward_full.csv')
WS = W.groupby('ticker').agg(picks=('rank', 'size'), pass_all_checks_2020_26=('out_pass', 'sum'), profitable_2020_26=('out_pnl', lambda x: int((x > 0).sum())), min_profit=('out_pnl', 'min'), max_profit=('out_pnl', 'max'), max_drop=('out_dd', 'max')).reset_index()
open('res/tables.md', 'w').write('\n\n'.join(['## AUDIT\n' + md(A), '## VALID\n' + md(V), '## RULEPASS\n' + md(RP.reset_index()), '## RULES\n' + md(R[['ticker', 'bot', 'pre', 'post', 'neigh', 'PASS']]),
    '## PASSERS\n' + md(PT), '## YEARS\n' + md(Y), '## WFS\n' + md(WS), '## WF\n' + md(W[W.ticker.isin(['AAPL', 'MSFT', 'NVDA', 'AMD', 'V'])])]))

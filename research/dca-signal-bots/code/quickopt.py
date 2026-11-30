# Full re-optimisation of the %R DCA (today's-price scaled, DST-fixed data). Pick on 2012-23, confirm 2024+.
import numpy as np, pandas as pd, sys, itertools, lib, lib2
from multiprocessing import Pool
P = sys.argv[1]; N = int(sys.argv[2]); SIGL = sys.argv[3].split(',')
def wr_sig(n, thr, M):
    h, l, c = pd.Series(M['dH']), pd.Series(M['dL']), pd.Series(M['dC'])
    s200 = c.rolling(200).mean(); up = (c > s200).values; dn = (c < s200).values
    wr = ((h.rolling(n).max() - c) / (h.rolling(n).max() - l.rolling(n).min()).replace(0, np.nan) * -100).values
    return np.nan_to_num(np.where((wr < -thr) & up, 1.0, np.where((wr > -(100 - thr)) & dn, -1.0, 0.0)))
G = dict(n=SIGL, thr=[0], dirm=['both', 'long'], win=['once', 'day'], step=[0.1, 0.15, 0.25, 0.4], stepm=[1.0, 1.5], ne=[0, 1, 2, 3],
         am=[1.0, 1.5, 2.0], tp=[0.1, 0.15, 0.2, 0.3], stop=[0.0, 1.0, 1.5, 3.0], exit=['nextopen', 'eod', 'nextdec', 'sigoff', '2day'], addm=[0, 1], filt=['none', 'calm'])
SIG = {}
def init():
    lib2.init(P)
    for n in G['n']:
        for t in G['thr']: SIG[(n, t)] = lib.daily(n)
def run(c, a, b, base=None, cap=3000.0):
    cfg = ('wr2', c['dirm'], c['win'], c['step'], c['stepm'], c['ne'], c['am'], c['tp'], c['stop'], c['exit'], c['addm'])
    return lib2.one(cfg, a, b, (None, 0, 0, 0, 'none', c['filt']), base=SIG[(c['n'], c['thr'])] if base is None else base, cap=cap)
def job(c):
    p = run(c, '2012-01-01', '2024-01-01'); q = run(c, '2024-01-01', '2026-12-01')
    return dict(c, pre_pnl=p[0], pre_dd=p[1], pre_n=p[2], pre_w=p[3], post_pnl=q[0], post_dd=q[1], post_n=q[2], post_w=q[3])
if __name__ == '__main__':
    rng = np.random.default_rng(5); keys = list(G); C = set()
    while len(C) < N:
        C.add(tuple(G[k][rng.integers(len(G[k]))] for k in keys))
    C = [dict(zip(keys, x)) for x in C]
    with Pool(4, initializer=init) as pool: R = pool.map(job, C, chunksize=16)
    D = pd.DataFrame(R); D.to_csv(f'res/quick_{P}{__import__('os').environ.get('TAG','')}.csv', index=False)
    ok = (D.pre_pnl > 0) & (D.pre_dd <= 300) & (D.pre_n >= 30) & (D.pre_w >= 0.6 * D.pre_n)
    print(P, len(D), 'pre pass', ok.sum(), 'also post ok', (ok & (D.post_pnl > 0) & (D.post_dd <= 300)).sum(), 'rankcorr', round(D.pre_pnl.rank().corr(D.post_pnl.rank()), 2), flush=True)
    print(D[ok].sort_values('pre_pnl', ascending=False).head(15).round(0).to_string(), flush=True)

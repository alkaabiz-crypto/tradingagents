# Stock CFD daily DCA test: paper rules A,B,U,I,T,W,D,Q,L unchanged + a small long-only grid per ticker, full pass checks.
import numpy as np, pandas as pd, sys, itertools, dlib
from multiprocessing import Pool
from rules import RULES
SPREAD, SLIP = 0.0005, 0.0002  # of price, assumed (Exness spec page not reachable); 1 share min lot, whole shares
PRE, POST = ('2012-01-01', '2024-01-01'), ('2024-01-01', '2026-12-01')
WF_IN, WF_OUT = ('2012-01-01', '2020-01-01'), ('2020-01-01', '2026-12-01')
GS = dict(step=[0.15, 0.25, 0.4, 0.6], tp=[0.2, 0.3, 0.5], stop=[0.0, 1.5, 3.0], ne=[1, 2], exit=['sigoff', '5day'],
          sig=['ibs', 'ibs10', 'rsi2', 'low5', 'dip2', 'turn_tue'], filt=['calm', 'none'])
def gcfg(step, tp, stop, ne, ex): return ('long', 'once', step, 1.0, ne, 1.0, tp, stop, ex, 0)

def load(t):
    Y = pd.read_csv(f'data/{t}_yahoo.csv', index_col=0, parse_dates=True); Y = Y[Y.index < '2026-11-30']  # today's bar is partial
    dlib.setup(Y, spread_pct=SPREAD, slip_pct=SLIP, L0=1.0, whole=True)

def m(r): return dict(pnl=r[0], dd=r[1], n=r[2], win=r[3] / max(r[2], 1), ddlow=r[7], blown=r[4])
def basic(r): return r[0] > 0 and r[1] <= 300 and r[2] >= 10 and r[3] >= 0.6 * r[2] and not r[4]

def baselines(sig, c, f, a, b):
    base = dlib.M['S'][sig]
    co = np.array([dlib.R(sig, c, f, a, b, base=np.where(base != 0, np.random.default_rng(s).choice([-1., 1.], len(base)), 0.), cap=1e6)[0] for s in range(8)])
    ok = np.where(dlib.M['atr'] > 0)[0]; ra = []
    for s in range(8):
        z = np.zeros_like(base); z[ok] = base[ok][np.random.default_rng(1000 + s).permutation(len(ok))]; ra.append(dlib.R(sig, c, f, a, b, base=z, cap=1e6)[0])
    ra = np.array(ra); return co.mean() + 2 * co.std(), ra.mean() + 2 * ra.std()

def years(sig, c, f): return {y: round(dlib.R(sig, c, f, f'{y}-01-01', f'{y+1}-01-01')[0]) for y in range(2012, 2027)}

def full(t, name, sig, c, f, neigh):
    out = dict(ticker=t, bot=name, sig=str(sig), filt=f, cfg=str(c)); allok = True
    for nm, (a, b) in (('pre', PRE), ('post', POST)):
        r = dlib.R(sig, c, f, a, b); out.update({f'{nm}_{k}': (round(v, 3) if k == 'win' else round(v)) for k, v in m(r).items()})
        cb, rb = baselines(sig, c, f, a, b); r2 = dlib.R(sig, c, f, a, b, cm=2.0)[0]
        out[f'{nm}_coin_m2sd'] = round(cb); out[f'{nm}_rand_m2sd'] = round(rb); out[f'{nm}_2xcost'] = round(r2)
        allok &= basic(r) and r[0] > cb and r[0] > rb and r2 > 0
    nb = [basic(dlib.R(sig, d, f, *PRE)) and basic(dlib.R(sig, d, f, *POST)) for d in neigh]
    out['neigh'] = f'{sum(nb)}/{len(nb)}'; allok &= len(nb) > 0 and sum(nb) >= len(nb) / 2
    out.update({f'y{y}': v for y, v in years(sig, c, f).items()}); out['PASS'] = bool(allok); return out

def rule_neigh(c):
    nb = []
    for i, k in ((2, .75), (2, 1.25), (6, .75), (6, 1.25), (7, .75), (7, 1.25)):
        d = list(c)
        if d[i] == 0: continue
        d[i] = round(d[i] * k, 3); nb.append(tuple(d))
    return nb

def grid_neigh(step, tp, stop, ne, ex):
    nb = []
    for key, val in (('step', step), ('tp', tp), ('stop', stop), ('ne', ne)):
        L = GS[key]; i = L.index(val)
        for j in (i - 1, i + 1):
            if 0 <= j < len(L):
                p = dict(step=step, tp=tp, stop=stop, ne=ne); p[key] = L[j]; nb.append(gcfg(p['step'], p['tp'], p['stop'], p['ne'], ex))
    return nb

def ticker(t):
    load(t); rows = []
    for name, (sig, c, f) in RULES.items(): rows.append(full(t, name, sig, c, f, rule_neigh(c)))
    pd.DataFrame(rows).to_csv(f'res/rules_{t}.csv', index=False)
    G = []
    for sig, f, step, tp, stop, ne, ex in itertools.product(GS['sig'], GS['filt'], GS['step'], GS['tp'], GS['stop'], GS['ne'], GS['exit']):
        c = gcfg(step, tp, stop, ne, ex); row = dict(ticker=t, sig=sig, filt=f, step=step, tp=tp, stop=stop, ne=ne, exit=ex)
        for nm, (a, b) in (('pre', PRE), ('post', POST), ('wfin', WF_IN), ('wfout', WF_OUT)):
            r = dlib.R(sig, c, f, a, b); row.update({f'{nm}_{k}': v for k, v in m(r).items()}); row[f'{nm}_basic'] = basic(r)
        G.append(row)
    G = pd.DataFrame(G); G.to_csv(f'res/grid_{t}.csv', index=False)
    P = []
    for _, g in G[G.pre_basic & G.post_basic].iterrows():
        st, tp, sp, ne, ex = g['step'], g['tp'], g['stop'], int(g['ne']), g['exit']; c = gcfg(st, tp, sp, ne, ex)
        o = full(t, f"grid {g['sig']} {g['filt']} step{st} tp{tp} stop{sp} ne{ne} {ex}", g['sig'], c, g['filt'], grid_neigh(st, tp, sp, ne, ex))
        P.append(o)
    P = pd.DataFrame(P); P.to_csv(f'res/gridpass_{t}.csv', index=False)
    # walk-forward of the selection: pick on 2012-19 only (basic checks there), rank by profit, test 2020-26
    W = G[G.wfin_basic].sort_values('wfin_pnl', ascending=False).head(5)
    W[['ticker', 'sig', 'filt', 'step', 'tp', 'stop', 'ne', 'exit', 'wfin_pnl', 'wfin_dd', 'wfin_n', 'wfin_win', 'wfout_pnl', 'wfout_dd', 'wfout_n', 'wfout_win']].to_csv(f'res/wf_{t}.csv', index=False)
    npass = int(P.PASS.sum()) if len(P) else 0
    msg = f"{t} rules PASS {sum(r['PASS'] for r in rows)}/9 | grid basic-both {len(P)} full PASS {npass} | WF top1 out {W.wfout_pnl.iloc[0]:.0f} dd{W.wfout_dd.iloc[0]:.0f}" if len(W) else f"{t} rules PASS {sum(r['PASS'] for r in rows)}/9 | grid basic-both {len(P)} PASS {npass} | WF none"
    print(msg, flush=True); return msg

if __name__ == '__main__':
    T = sys.argv[1:]
    with Pool(3) as p: p.map(ticker, T, chunksize=1)

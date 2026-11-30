# Validate the daily worst-case engine on US500 against the 1-minute engine results (results/portall/portall_SPXUSD.csv).
import numpy as np, pandas as pd, dlib
from rules import RULES
Z = dict(np.load('/home/user/dca/m_SPXUSD.npz'))
dates = pd.DatetimeIndex(Z['dates'].astype('datetime64[D]'))
D = pd.DataFrame({'Open': Z['dO'], 'High': Z['dH'], 'Low': Z['dL'], 'Close': Z['dC']}, index=dates)
sig = {k[2:]: Z[k].copy() for k in Z if k.startswith('D_')}
# decision-to-decision bars from the minute data (include the overnight CFD session): day i = minutes with di == i-1
di = Z['di']; m = di >= 0; g = di[m]; o, h, l, c = Z['o'][m], Z['h'][m], Z['l'][m], Z['c'][m]
st = np.r_[0, np.flatnonzero(np.diff(g)) + 1]; gid = g[st]
FO = np.full(len(D), np.nan); FH = FO.copy(); FL = FO.copy(); FC = FO.copy()
FO[gid + 1 < len(D)] = 0
ok = gid + 1 < len(D); j = gid[ok] + 1
FO[j] = o[st][ok]; FH[j] = np.maximum.reduceat(h, st)[ok]; FL[j] = np.minimum.reduceat(l, st)[ok]; FC[j] = Z['dC'][j]
for a in (FO, FH, FL, FC):
    bad = np.isnan(a); a[bad] = Z['dC'][bad]
FH = np.maximum(FH, FC); FL = np.minimum(FL, FC)
G = pd.read_csv('data/GSPC_yahoo.csv', index_col=0, parse_dates=True); G = G[(G.index >= '2010-01-01') & (G.index < '2026-11-30')]
P = pd.read_csv('/home/user/tradingagents/research/dca-signal-bots/results/portall/portall_SPXUSD.csv').set_index('bot')
PER = [('2014-01-01', '2024-01-01'), ('2012-01-01', '2024-01-01'), ('2024-01-01', '2026-12-01')]
rows = []
import sys
dlib.TPMODE[0] = int(sys.argv[1]) if len(sys.argv) > 1 else 0
for var in ['session', 'full', 'yahoo']:
    if var == 'yahoo': dlib.setup(G, spread_abs=0.40, slip_abs=0.10, L0=0.14, whole=False)
    else: dlib.setup(D, sigD=dict(sig), spread_abs=0.40, slip_abs=0.10, L0=0.14, whole=False, bars=None if var == 'session' else (FO, FH, FL, FC))
    for nm, (s, c, f) in RULES.items():
        r = {}
        for (a, b), lab in zip(PER, ['2014-23', '2012-23', '2024+']):
            x = dlib.R(s, c, f, a, b); r[lab] = f"{x[0]:.0f} dd{x[1]:.0f}/{x[7]:.0f} n{x[2]} w{x[3]/max(x[2],1):.0%}"
        rows.append(dict(bars=var, bot=nm, minute_2014_23=P.loc[nm, 'pre'], daily_2014_23=r['2014-23'], minute_2024=P.loc[nm, 'post'], daily_2024=r['2024+'], daily_2012_23=r['2012-23']))
O = pd.DataFrame(rows); O.to_csv(f'res/validate_us500_tpmode{dlib.TPMODE[0]}.csv', index=False); print(O.to_string())

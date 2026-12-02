# News filter on the 6-bot plan (U,I,T,W,D,V): skip new baskets before FOMC/CPI/NFP and/or close open baskets 5 min before.
import sys, os, json, numpy as np, pandas as pd
os.chdir('/home/user/hd/new'); sys.path.insert(0, '.'); sys.path.insert(0, '/home/user/hd')
import lib, lib2, events; from eng3 import run3
import importlib.util
spec = importlib.util.spec_from_file_location('dpp', '/mnt/project-files/tradingagents-lab/dca_paper/dca_paper.py'); dp = importlib.util.module_from_spec(spec); spec.loader.exec_module(dp)
src = open('/home/user/hd/ev.py').read(); a = src.index('_cache = {}'); b = src.index('dp.yahoo = yahoo'); exec(src[a:b]); dp.yahoo = yahoo
MK = {'ES=F': 'SPXUSD', 'NQ=F': 'NSXUSD'}; MH = {'5day': 7200, 'eod': 390, 'nextopen': 1000, '2day': 2000}
CODES = ['U', 'I', 'T', 'W', 'D', 'V']
ME = dict(np.load('/home/user/hd/new/m_EURUSD.npz'))
EV0 = {'FOMC': events.fomc(), 'NFP': events.spike_days(ME, 1, 10, [4]), 'CPI': events.spike_days(ME, 9, 17, [0, 1, 2, 3, 4])}
PREP = {}
def prep(b):
    p = MK[b['fut']]; lib2.init(p); M = {k: v for k, v in lib.M.items()}
    D = pd.DataFrame({'Open': M['dO'], 'High': M['dH'], 'Low': M['dL'], 'Close': M['dC']}, index=pd.to_datetime(M['dates'], unit='D'))
    s200 = D.Close.rolling(200).mean(); up = (D.Close > s200).values; dn = (D.Close < s200).values
    sig = dp.signal(b['sig'], D, up, dn, b).astype(float)
    if b.get('filt') == 'calm': sig = lib2.dsig('x', 'calm', sig)
    if b['dirm'] == 'long': sig = np.where(sig > 0, sig, 0.0)
    return M, sig
def run_bot(code, evs, mode, hours):
    b = [x for x in dp.BOTS.values() if x['code'] == code][0]
    if code not in PREP: PREP[code] = prep(b)
    M, sig = PREP[code]; valid, dic = M['valid'], M['dic']; t = M['t']
    s = np.where(valid, sig[dic], 0.0); allow = valid & ((M['since'] < 5) if b.get('win', 'once') == 'once' else True)
    z = np.zeros(len(s), np.bool_)
    if b['exit'] == 'sigoff': eL = M['dec0'] & M['exL_d'][dic]; eS = M['dec0'] & M['exS_d'][dic]
    else: eL = z.copy(); eS = z.copy()
    eL = eL.copy(); eS = eS.copy(); allow = np.asarray(allow, np.bool_).copy()
    T = np.sort(np.array([np.datetime64(x, 'm').astype(np.int64) for v in evs.values() for x in v]))
    if mode in ('skip', 'both'):  # no new basket in the `hours` before an event (and until 30 min after)
        j = np.searchsorted(T, t); nxt = np.where(j < len(T), T[np.clip(j, 0, len(T) - 1)], 10**12)
        prv = np.where(j > 0, T[np.clip(j - 1, 0, len(T) - 1)], -10**12)
        blk = ((nxt - t) <= hours * 60) | ((t - prv) < 30); allow &= ~blk
    if mode in ('close', 'both'):  # flatten 5 minutes before the event
        k = np.searchsorted(t, T - 5); k = k[k < len(t)]; eL[k] = True; eS[k] = True
    L = np.zeros(12); L[:len(b['lots'])] = b['lots']; eqp = np.full(len(s), np.nan); rec = np.zeros((20000, 4))
    r = run3(M['o'], M['h'], M['l'], M['c'], s, allow, M['trend'], eL, eS, M['atr'], lib.idx('2012-03-01'), len(s), b['step'], b['stepm'], L, b['ne'], b['tp'], b['stop'], MH.get(b['exit'], 0),
             b['cs'], b['spread'], b['slip'], 3000.0, rec, M['scl'], b.get('addm', 1), 0.0, 0.0, b['tptr'], z, z, eqp)
    rec = rec[:r[6]]; idx = pd.to_datetime(t, unit='m'); rl = np.zeros(len(s))
    for x in rec: rl[int(x[1]):] += x[2]
    return pd.Series(np.where(np.isnan(eqp), rl, eqp), index=idx).resample('15min').min().ffill()
def plan(evs, mode, hours):
    E = pd.DataFrame({c: run_bot(c, evs, mode, hours) for c in CODES}).ffill().fillna(0); return E.sum(axis=1)
def stats(s):
    y = s.resample('YE').last().diff(); y.iloc[0] = s.resample('YE').last().iloc[0]
    def dd(x): return round(float((x - x.cummax()).min()))
    return dict(y={int(k.year): round(float(v)) for k, v in y.items()}, p1219=round(float(s[:'2019'].iloc[-1])), p2026=round(float(s.iloc[-1] - s[:'2019'].iloc[-1])),
                drop=dd(s), drop1219=dd(s[:'2019']), drop2026=dd(s['2020':]))
if __name__ == '__main__':
    base = plan(EV0, 'none', 0); B = stats(base); print('BASE', json.dumps(B), flush=True); base.to_pickle('/home/user/hd/plan_base.pkl')
    rng = np.random.default_rng(3)
    for mode, h in (('skip', 24), ('skip', 48), ('close', 0), ('both', 24), ('both', 48)):
        s = plan(EV0, mode, h); S = stats(s)
        # placebo: same filter on event dates shifted by a random 1-10 weeks (each event type its own shift), 20 draws
        pl = []
        for k in range(20):
            evp = {n: [x + pd.Timedelta(days=int(rng.choice([-1, 1]) * 7 * rng.integers(1, 11))) for x in v] for n, v in EV0.items()}
            pl.append(stats(plan(evp, mode, h)))
        dprof = S['p2026'] + S['p1219'] - B['p2026'] - B['p1219']; ddrop = S['drop'] - B['drop']
        pprof = np.mean([x['p2026'] + x['p1219'] - B['p2026'] - B['p1219'] >= dprof for x in pl]); pdrop = np.mean([x['drop'] - B['drop'] >= ddrop for x in pl])
        print(mode, h, json.dumps(S), 'profit change', dprof, 'drop change', ddrop, 'placebo p(profit)', pprof, 'p(drop)', pdrop, flush=True)

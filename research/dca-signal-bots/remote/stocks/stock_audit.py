# Stock CFD audit: 9:30 NY open spike Jan/Jul, Jan-vs-Jul profile lag, daily 16:00 closes vs Yahoo (split-adj) winter/summer,
# +-1 day shift test (from audit.run) + SPY vs histdata SPXUSD daily return correlation.
import audit, lib, numpy as np, pandas as pd, sys
for k in lib.STK: audit.EXP[k] = (k, '16:00', 'America/New_York', '09:30')
def daily_close(p):
    lib.init(p); t = pd.to_datetime(lib.M['t'], unit='m').tz_localize('UTC').tz_convert('America/New_York').tz_localize(None)
    m = (t.hour * 60 + t.minute) <= 959
    return pd.Series(lib.M['c'][m], index=t[m].normalize()).groupby(level=0).last()
if __name__ == '__main__':
    for p in sys.argv[1:]:
        try: print(audit.run(p), flush=True)
        except Exception as e: print(p, 'ERROR', e, flush=True)
    if 'SPY' in sys.argv[1:]:
        a = daily_close('SPY'); b = daily_close('SPXUSD'); j = pd.concat([a, b], axis=1, keys=['spy', 'spx']).dropna().pct_change().dropna()
        c0 = j.spy.corr(j.spx); print({'SPY_vs_SPXUSD_corr': round(c0, 3), 'shift+1/-1': (round(j.spy.shift(1).corr(j.spx), 3), round(j.spy.shift(-1).corr(j.spx), 3)), 'PASS': bool(c0 > 0.97)}, flush=True)

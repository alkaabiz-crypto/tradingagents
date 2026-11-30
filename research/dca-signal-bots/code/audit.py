# Data/time audit (mandatory before any report). Checks: open spike & close minute in Jan vs Jul (UTC), gold 17:00 NY break,
# 8:30 NY news spike, and daily session closes vs Yahoo official closes (return corr + level/ shift check).
import lib, numpy as np, pandas as pd, json, urllib.request, sys
EXP = {  # market: (yahoo symbol, session-close local time, tz, open local time)
 'SPXUSD': ('^GSPC', '16:00', 'America/New_York', '09:30'), 'NSXUSD': ('^NDX', '16:00', 'America/New_York', '09:30'),
 'XAUUSD': ('GC=F', '13:30', 'America/New_York', '08:30'), 'EURUSD': ('EURUSD=X', None, 'America/New_York', '08:30'),
 'GRXEUR': ('^GDAXI', '17:30', 'Europe/Berlin', '09:00'), 'UKXGBP': ('^FTSE', '16:30', 'Europe/London', '08:00'),
 'JPXJPY': ('^N225', '15:00', 'Asia/Tokyo', '09:00'), 'XAGUSD': ('SI=F', '13:25', 'America/New_York', '08:30'), 'BCOUSD': ('BZ=F', '14:30', 'America/New_York', '08:30'),
 'WTIUSD': ('CL=F', '14:30', 'America/New_York', '08:30'), 'BTC': ('BTC-USD', None, 'UTC', None), 'ETH': ('ETH-USD', None, 'UTC', None),
 'ETXEUR': ('^STOXX50E', '17:30', 'Europe/Berlin', '09:00'), 'FRXEUR': ('^FCHI', '17:30', 'Europe/Paris', '09:00'), 'AUXAUD': ('^AXJO', '16:00', 'Australia/Sydney', '10:00'), 'HKXHKD': ('^HSI', '16:00', 'Asia/Hong_Kong', '09:30'),
 'GBPUSD': ('GBPUSD=X', None, 'America/New_York', '08:30'), 'USDJPY': ('JPY=X', None, 'America/New_York', '08:30'), 'AUDUSD': ('AUDUSD=X', None, 'America/New_York', '08:30')}
def yahoo(sym):
    u = f"https://query1.finance.yahoo.com/v8/finance/chart/{sym}?interval=1d&period1=1325376000&period2=1795000000"
    r = json.load(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=60))["chart"]["result"][0]
    return pd.Series(r["indicators"]["quote"][0]["close"], index=pd.to_datetime(r["timestamp"], unit="s").normalize()).dropna()
def run(p):
    lib.init(p); M = lib.M; t = pd.to_datetime(M['t'], unit='m'); c = M['c']
    sym, close_t, tz, open_t = EXP[p]; res = {'market': p}; ok = True
    lt = t.tz_localize('UTC').tz_convert(tz).tz_localize(None)
    r = np.abs(np.diff(np.log(c), prepend=np.nan)); df = pd.DataFrame({'r': r, 'm': t.month, 'y': t.year, 'hm': lt.hour * 60 + lt.minute})
    if open_t:
        oh, om = map(int, open_t.split(':')); target = oh * 60 + om
        for mon in (1, 7):
            d = df[(df.m == mon) & (df.y.between(2014, 2023))].groupby('hm').r.mean()
            pre = d.loc[target - 30:target - 3].mean(); at = d.loc[target - 1:target + 2]; peak = int(at.idxmax())
            ratio = at.max() / pre; good = ratio > 1.8
            res[f'spike_{mon}'] = f'{peak // 60:02d}:{peak % 60:02d} x{ratio:.1f} vs prior 30m'; ok &= good
    if tz != 'UTC':  # winter vs summer intraday volatility profile must line up at lag 0 (not +-60 min)
        pj = df[(df.m == 1) & (df.y.between(2014, 2023))].groupby('hm').r.mean().reindex(range(1440)).interpolate()
        pl = df[(df.m == 7) & (df.y.between(2014, 2023))].groupby('hm').r.mean().reindex(range(1440)).interpolate()
        lags = {L: pj.corr(pl.shift(L)) for L in (-60, 0, 60)}
        res['profile_lag_corr'] = {k: round(v, 3) for k, v in lags.items()}; ok &= lags[0] > max(lags[-60], lags[60])
    if p == 'XAUUSD':
        for mon in (1, 7):
            cnt = df[(df.m == mon) & (df.y.between(2014, 2023)) & (pd.Series(lt.dayofweek) < 4).values].groupby('hm').size().reindex(range(1440), fill_value=0)
            gap = cnt.loc[17 * 60:17 * 60 + 59].mean() < 0.2 * cnt.median()
            res[f'break17_{mon}'] = bool(gap); ok &= gap
    # daily close check vs Yahoo
    if close_t:
        ch, cm = map(int, close_t.split(':')); m = (lt.hour * 60 + lt.minute) <= ch * 60 + cm - 1
        s = pd.Series(c[m], index=lt[m].normalize()).groupby(level=0).last()
    else:
        s = pd.Series(c, index=lt.normalize()).groupby(level=0).last()
    y = yahoo(sym); j = pd.concat([s, y], axis=1, keys=['d', 'y'], sort=True).dropna(); j = j[j.index.year >= 2014]
    rc = j.pct_change().dropna(); corr = rc.d.corr(rc.y)
    # shift test: does correlation improve when our series is shifted by a day? (would mean misaligned days)
    c1 = rc.d.shift(1).corr(rc.y); cm1 = rc.d.shift(-1).corr(rc.y)
    for season, mm in (('winter', [1, 2, 12]), ('summer', [6, 7, 8])):
        x = rc[rc.index.month.isin(mm)]; res[f'corr_{season}'] = round(x.d.corr(x.y), 3)
    res['corr_all'] = round(corr, 3); res['corr_shift+1/-1'] = (round(c1, 3), round(cm1, 3))
    thr = 0.9 if close_t else 0.8
    ok &= corr > thr and corr > max(c1, cm1) and min(res['corr_winter'], res['corr_summer']) > thr - 0.05 and abs(res['corr_winter'] - res['corr_summer']) < 0.08
    res['PASS'] = bool(ok); return res
if __name__ == '__main__':
    for p in sys.argv[1:]:
        try: print(run(p), flush=True)
        except Exception as e: print(p, 'ERROR', e, flush=True)

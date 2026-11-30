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
 'GBPUSD': ('GBPUSD=X', None, 'America/New_York', '08:30'), 'USDJPY': ('JPY=X', None, 'America/New_York', '08:30'), 'AUDUSD': ('AUDUSD=X', None, 'America/New_York', '08:30'),
 'USDCAD': ('CAD=X', None, 'America/New_York', '08:30'), 'USDCHF': ('CHF=X', None, 'America/New_York', '08:30'), 'NZDUSD': ('NZDUSD=X', None, 'America/New_York', '08:30'),
 'EURJPY': ('EURJPY=X', None, 'America/New_York', '08:30'), 'GBPJPY': ('GBPJPY=X', None, 'America/New_York', '08:30'), 'EURGBP': ('EURGBP=X', None, 'America/New_York', '08:30'),
 'AUDJPY': ('AUDJPY=X', None, 'America/New_York', '08:30'), 'EURCHF': ('EURCHF=X', None, 'America/New_York', '08:30'), 'EURAUD': ('EURAUD=X', None, 'America/New_York', '08:30'),
 'GBPAUD': ('GBPAUD=X', None, 'America/New_York', '08:30')}
FX = {'EURUSD', 'GBPUSD', 'USDJPY', 'AUDUSD', 'USDCAD', 'USDCHF', 'NZDUSD', 'EURJPY', 'GBPJPY', 'EURGBP', 'AUDJPY', 'EURCHF', 'EURAUD', 'GBPAUD'}
OIL = {'BCOUSD', 'WTIUSD'}
# Market-specific news anchor (replaces the generic 08:30 NY spike): oil = weekly EIA inventory report, Wednesday 10:30 NY.
# Wednesday 10:30-10:32 mean |1m return| vs the same minutes on Mon/Tue/Thu/Fri, Jan and Jul separately; must also peak at lag 0 (not 09:30 or 11:30).
def oil_anchor(df, dow, res):
    ok = True
    for mon in (1, 7):
        x = df[(df.m == mon) & (df.y.between(2014, 2023))].assign(dow=dow[(df.m == mon) & (df.y.between(2014, 2023))])
        wed = x[x.dow == 2].groupby('hm').r.mean(); oth = x[x.dow.isin([0, 1, 3, 4])].groupby('hm').r.mean()
        ex = {L: wed.loc[630 + L:632 + L].mean() / oth.loc[630 + L:632 + L].mean() for L in (-60, 0, 60)}
        at = wed.loc[629:632]; peak = int(at.idxmax())
        good = ex[0] > 1.8 and ex[0] > 1.5 * max(ex[-60], ex[60]) and 630 <= peak <= 631
        res[f'eia_wed_{mon}'] = f'peak {peak // 60:02d}:{peak % 60:02d} wed/other x{ex[0]:.1f} (at -60m x{ex[-60]:.1f}, +60m x{ex[60]:.1f})'; ok &= good
    return ok
# EURGBP, GBPAUD: the US 08:30 NY release moves these GBP crosses little; its news anchor is UK data in London time
# (ONS releases at 09:30 London until 2018, 07:00 London from 2018/19). Must spike x1.8+ on the exact minute in Jan and Jul.
def uk_anchor(t, c, res):
    lt = t.tz_localize('UTC').tz_convert('Europe/London').tz_localize(None); ok = True
    df = pd.DataFrame({'r': np.abs(np.diff(np.log(c), prepend=np.nan)), 'm': t.month, 'y': t.year, 'hm': lt.hour * 60 + lt.minute})
    for yrs, tg in (((2014, 2017), 570), ((2019, 2023), 420)):
        for mon in (1, 7):
            d = df[(df.m == mon) & df.y.between(*yrs)].groupby('hm').r.mean(); pre = d.loc[tg - 30:tg - 3].mean(); at = d.loc[tg - 1:tg + 2]; pk = int(at.idxmax())
            res[f'uk_{yrs[0]}-{yrs[1]}_{mon}'] = f'{pk // 60:02d}:{pk % 60:02d} London x{at.max() / pre:.1f}'; ok &= at.max() / pre > 1.8 and pk == tg
    return ok
# FX: Yahoo daily FX bars are dated by the London day (fx_yahoo_check.py). Compare London-day closes over lags -2..2;
# the best lag must be +1 (as for EURUSD/GBPUSD reference) in BOTH winter and summer with corr > 0.9 and the other lags ~0.
def fx_yahoo(t, c, sym, res):
    u = f"https://query1.finance.yahoo.com/v8/finance/chart/{sym}?interval=1d&period1=1388534400&period2=1795000000"
    r = json.load(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=60))["chart"]["result"][0]
    ts = pd.to_datetime(r["timestamp"], unit="s"); y = pd.Series(r["indicators"]["quote"][0]["close"], index=ts.tz_localize('UTC').tz_convert('Europe/London').tz_localize(None).normalize()).dropna()
    y = y[~y.index.duplicated()]
    lt = t.tz_localize('UTC').tz_convert('Europe/London').tz_localize(None); s = pd.Series(c, index=lt.normalize()).groupby(level=0).last()
    out = {}
    for lag in range(-2, 3):
        j = pd.concat([s.shift(lag), y], axis=1, keys=['d', 'y'], sort=True).dropna(); rc = j.pct_change().dropna()
        rc = rc[(rc.d.abs() < 0.1) & (rc.y.abs() < 0.1)]  # drop bad Yahoo prints
        w = rc[rc.index.month.isin([1, 2, 12])]; sm = rc[rc.index.month.isin([6, 7, 8])]
        out[lag] = (round(rc.d.corr(rc.y), 3), round(w.d.corr(w.y), 3), round(sm.d.corr(sm.y), 3))
    res['yahoo_london_lag_corr(all,win,sum)'] = out
    best = max(out, key=lambda k: out[k][0])
    return best == 1 and min(out[1]) > 0.9 and abs(out[1][1] - out[1][2]) < 0.08 and max(out[k][0] for k in out if k != 1) < 0.5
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
        for mon in ((1, 7) if p not in OIL | {'EURGBP', 'GBPAUD'} else ()):
            d = df[(df.m == mon) & (df.y.between(2014, 2023))].groupby('hm').r.mean()
            pre = d.loc[target - 30:target - 3].mean(); at = d.loc[target - 1:target + 2]; peak = int(at.idxmax())
            ratio = at.max() / pre; good = ratio > 1.8
            res[f'spike_{mon}'] = f'{peak // 60:02d}:{peak % 60:02d} x{ratio:.1f} vs prior 30m'; ok &= good
    if tz != 'UTC':  # winter vs summer intraday volatility profile must line up at lag 0 (not +-60 min)
        pj = df[(df.m == 1) & (df.y.between(2014, 2023))].groupby('hm').r.mean().reindex(range(1440)).interpolate()
        pl = df[(df.m == 7) & (df.y.between(2014, 2023))].groupby('hm').r.mean().reindex(range(1440)).interpolate()
        lags = {L: pj.corr(pl.shift(L)) for L in (-60, 0, 60)}
        res['profile_lag_corr'] = {k: round(v, 3) for k, v in lags.items()}; ok &= lags[0] > max(lags[-60], lags[60])
    if p in ('EURGBP', 'GBPAUD'): ok &= uk_anchor(t, c, res)
    if p in OIL: ok &= oil_anchor(df, np.asarray(lt.dayofweek), res)
    if p in FX:
        ok &= fx_yahoo(t, c, sym, res); res['PASS'] = bool(ok); return res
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

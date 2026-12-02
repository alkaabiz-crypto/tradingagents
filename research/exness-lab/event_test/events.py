# Event calendar for the 'sell before big news' test (tradingagents). Times in New York -> UTC.
import numpy as np, pandas as pd, sys
sys.path.insert(0, '/home/user/hd/new')
from lib2 import FOMC
def ny2utc(d, hhmm):
    t = pd.Timestamp(f"{d} {hhmm}").tz_localize('America/New_York'); return t.tz_convert('UTC').tz_localize(None)
def fomc():
    out = []
    for d in FOMC:
        if d in ('2020-03-03', '2020-03-15'): continue  # unscheduled emergency moves: not knowable in advance
        out.append(ny2utc(d, '12:30' if d < '2013' else '14:00'))
    return out
def spike_days(M, lo, hi, dows):
    """Days with the 08:30 NY release, found from the EURUSD 1-min spike (one per month): the scheduled date is public in advance;
    the data only recovers it. lo/hi = day-of-month window, dows = allowed weekdays."""
    t = pd.to_datetime(M['t'], unit='m'); ny = t.tz_localize('UTC').tz_convert('America/New_York').tz_localize(None)
    r = (M['h'] - M['l']) / M['c']; df = pd.DataFrame({'r': r, 'd': ny.normalize(), 'm': ny.hour * 60 + ny.minute})
    a = df[(df.m >= 510) & (df.m < 515)].groupby('d').r.sum(); b = df[(df.m >= 480) & (df.m < 510)].groupby('d').r.mean() * 5
    z = (a / b).dropna(); z = z[(z.index.day >= lo) & (z.index.day <= hi) & z.index.dayofweek.isin(dows)]
    best = z.groupby(z.index.to_period('M')).idxmax(); ratio = z.loc[best.values]
    return [ny2utc(str(d.date()), '08:30') for d, v in ratio.items() if v > 3]
JH = ['2012-08-31', '2014-08-22', '2016-08-26', '2017-08-25', '2018-08-24', '2019-08-23', '2020-08-27', '2021-08-27', '2022-08-26', '2023-08-25', '2024-08-23', '2025-08-22']
def jackson(): return [ny2utc(d, '10:00') for d in JH]

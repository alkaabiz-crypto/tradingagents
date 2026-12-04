#!/usr/bin/env python3
"""tradingagents 3-down quick split: data/DST audit + mirror check of TA_Down3Q_EA.mq5 vs robust_dip_paper.bot().
REFERENCE = tradingagents-lab/robust_dip_paper/robust_dip_paper.py bot() itself (rules 'down3q' = TP 0.3 and 'down3' = TP 0.8),
            its yahoo() swapped for cash-session daily bars built from the same CFD minute data (zoneinfo), START = 2024-11-01.
EA PORT   = Python port of the EA: its own clock functions (incl. Sydney DST), M30 cash-session bars (>= 60% bars), 3-down + SMA200,
            ATR14, entry at the first minute at/after the cash close, broker TP/stop on CFD minute bars (stop first if both in one minute),
            no entry while open or on a day the order closed.
Same data for both: histdata 1-min CFD (Athens-7h -> UTC, audited below)."""
import sys, os, json, time, urllib.request, importlib.util, bisect, datetime as dt, numpy as np, pandas as pd
from zoneinfo import ZoneInfo
sys.path.insert(0, "/home/user/setc/code"); import load as LD
TA = "/mnt/project-files/tradingagents-lab/robust_dip_paper/robust_dip_paper.py"
UTC = dt.timezone.utc
# name: (histdata, tz name, EA tz code, open, close, yahoo, paper cost key)
IX = {"US500": ("SPXUSD", "America/New_York", 1, 930, 1600, "^GSPC", "US500"), "USTEC": ("NSXUSD", "America/New_York", 1, 930, 1600, "^NDX", "USTEC"),
      "GER40": ("GRXEUR", "Europe/Berlin", 3, 900, 1730, "^GDAXI", "DE30 (GER40)"), "UK100": ("UKXGBP", "Europe/London", 2, 800, 1630, "^FTSE", "UK100"),
      "JP225": ("JPXJPY", "Asia/Tokyo", 4, 900, 1530, "^N225", "JP225"), "FR40": ("FRXEUR", "Europe/Paris", 3, 900, 1730, "^FCHI", "FR40"),
      "AUS200": ("AUXAUD", "Australia/Sydney", 6, 1000, 1600, "^AXJO", "AUS200"), "HK50": ("HKXHKD", "Asia/Hong_Kong", 5, 930, 1600, "^HSI", "HK50")}
OUT = []
def say(*a): s = " ".join(map(str, a)); print(s, flush=True); OUT.append(s)
def imp(n, p): sp = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m

# ---- EA clock port ----
import time as _t
def g(t): return _t.gmtime(t)
def MakeDate(y, m, d): return int(dt.datetime(y, m, d, tzinfo=UTC).timestamp())
def dow(t): return (g(t).tm_wday + 1) % 7
def NthSunday(y, m, n): t = MakeDate(y, m, 1); return t + ((7 - dow(t)) % 7 + 7 * (n - 1)) * 86400
def LastSunday(y, m): e = (MakeDate(y + 1, 1, 1) if m == 12 else MakeDate(y, m + 1, 1)) - 86400; return e - dow(e) * 86400
def EUS(u): y = g(u).tm_year; return LastSunday(y, 3) + 3600 <= u < LastSunday(y, 10) + 3600
def USS(u): y = g(u).tm_year; return NthSunday(y, 3, 2) + 7 * 3600 <= u < NthSunday(y, 11, 1) + 6 * 3600
def AUS(u): y = g(u).tm_year; return u >= NthSunday(y, 10, 1) - 8 * 3600 or u < NthSunday(y, 4, 1) - 8 * 3600
def TZO(tz, u): return {1: -4 if USS(u) else -5, 2: 1 if EUS(u) else 0, 3: 2 if EUS(u) else 1, 4: 9, 5: 8, 6: 11 if AUS(u) else 10}[tz]
def ToLocal(tz, u): return u + TZO(tz, u) * 3600

def check_clock():
    bad = 0
    for name, (_, tzn, tz, *_r) in IX.items():
        Z = ZoneInfo(tzn)
        for h in range(0, 7 * 366 * 24):
            u = MakeDate(2024, 1, 1) + h * 3600
            if TZO(tz, u) * 3600 != dt.datetime.fromtimestamp(u, UTC).astimezone(Z).utcoffset().total_seconds(): bad += 1
    say(f"EA clock (NY, London, Frankfurt/Paris, Tokyo, Hong Kong, Sydney) vs tz database, every hour 2024-2030: {bad} differences")
    return bad == 0

# ---- data + audit ----
def mins(hhmm): return hhmm // 100 * 60 + hhmm % 100
def audit(name, df):
    hd, tzn, tz, o, c, ysym, _ = IX[name]; Z = ZoneInfo(tzn); ok = True
    loc = df.index.tz_convert(Z); mm = loc.hour * 60 + loc.minute
    r = pd.Series(np.abs(np.diff(np.log(df.c.values), prepend=np.nan)), index=df.index)
    lon = df.index.tz_convert("Europe/London"); ny = df.index.tz_convert("America/New_York")
    off = lambda x: (x.tz_localize(None) - df.index.tz_localize(None)) / pd.Timedelta(hours=1)
    lab = np.where((off(ny) == -4) & (off(lon) == 0), "mismatch", np.where(off(loc) != off(loc).min(), "summer", "winter")) if name not in ("JP225", "HK50") else np.where((off(ny) == -4) & (off(lon) == 0), "mismatch", np.where(off(ny) == -4, "summer", "winter"))
    res = []
    for p in ("winter", "summer", "mismatch"):
        nyhm = ny.hour * 100 + ny.minute
        m = (lab == p) & (loc.weekday < 5) & ~np.isnan(r.values) & ~((nyhm >= 1800) & (nyhm < 1805))  # skip the CFD daily reopen (18:00 NY)
        s = r[m].groupby(mm[m]).mean(); top = [int(x) for x in s.sort_values(ascending=False).index[:4]]
        good = mins(o) in top[:3] or (mins(o) + 1) in top[:2]
        ok &= good; res.append(f"{p}: top local minutes {[f'{t//60:02d}:{t%60:02d}' for t in top]}")
    say(f"{'PASS' if ok else 'FAIL'} {name} ({hd}) cash-open spike at {o//100:02d}:{o%100:02d} local in winter/summer/US-UK mismatch weeks | " + "; ".join(res))
    return ok
def daily(name, df):
    """cash-session daily bars with zoneinfo (independent of the EA clock)"""
    hd, tzn, tz, o, c, *_ = IX[name]; Z = ZoneInfo(tzn); loc = df.index.tz_convert(Z); mm = loc.hour * 60 + loc.minute
    m = (mm >= mins(o)) & (mm < mins(c)); x = df[m].assign(day=pd.DatetimeIndex(loc[m].date))
    D = x.groupby("day").agg(high=("h", "max"), low=("l", "min"), close=("c", "last"), n=("c", "size"))
    return D[D.n >= 0.6 * (mins(c) - mins(o))]
def yahoo_check(name, D):
    ysym = IX[name][5]
    u = f"https://query2.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(ysym)}?period1=1704067200&period2=1796400000&interval=1d"
    for k in range(4):
        try:
            r = json.load(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=30))["chart"]["result"][0]; break
        except Exception as e:
            time.sleep(15 + 10 * k); r = None
    if r is None: say(f"  (Yahoo {ysym} not reachable: 2nd-source close check skipped)"); return None
    idx = pd.to_datetime(np.array(r["timestamp"]) + r["meta"].get("gmtoffset", 0), unit="s").normalize()
    Y = pd.Series(r["indicators"]["quote"][0]["close"], index=idx).dropna()
    j = D.close.to_frame().join(Y.rename("y"), how="inner")
    a = (np.sign(j.close.diff()) == np.sign(j.y.diff()))[1:].mean()
    e = (j.close / j.y - 1).abs()
    say(f"{'PASS' if a > 0.9 else 'FAIL'} {name}: CFD cash-close up/down days agree with official {ysym} on {a*100:.1f}% of {len(j)-1} days (level gap median {e.median()*100:.2f}%: CFD vs cash index)")
    return a > 0.9

# ---- reference: paper bot() ----
def reference(name, D, rule):
    P = imp("rdp", TA); P.START = "2024-11-01"
    P.yahoo = lambda sym: D[["high", "low", "close"]].copy()
    P.pd.Timestamp.now  # untouched
    x = P.bot(name, IX[name][5], P.MK[IX[name][6]][1], rule=rule)
    return [(t["opened"], t["closed"], t["why"]) for t in x["trades"]], x

# ---- EA port ----
def ea_port(name, df, tpm):
    hd, tzn, tz, o, c, *_ = IX[name]
    T = df.index.as_unit("s").asi8; O, H, L, C = df.o.values, df.h.values, df.l.values, df.c.values
    # M30 bars (UTC-aligned 30-min buckets = server GMT+0 bars)
    m30 = df.resample("30min").agg({"o": "first", "h": "max", "l": "min", "c": "last"}).dropna()
    t30 = m30.index.as_unit("s").asi8
    loc = np.array([ToLocal(tz, int(t)) for t in t30]); mm = (loc % 86400) // 60; dd = loc - loc % 86400
    ins = (mm >= mins(o)) & (mm < mins(c)); need = int(np.ceil(0.6 * (mins(c) - mins(o)) / 30))
    S = {}
    for d, h, l, cc in zip(dd[ins], m30.h.values[ins], m30.l.values[ins], m30.c.values[ins]):
        e = S.get(d)
        if e is None: S[d] = [h, l, cc, 1]
        else: e[0] = max(e[0], h); e[1] = min(e[1], l); e[2] = cc; e[3] += 1
    days = [d for d in sorted(S) if S[d][3] >= need]; cl = np.array([S[d][2] for d in days]); hi = np.array([S[d][0] for d in days]); lo = np.array([S[d][1] for d in days])
    start = MakeDate(2024, 11, 1); trades = []; pos = None; last_exit_day = None
    for j in range(len(days)):
        d = days[j]
        # exits between the previous decision and this day's close
        close_utc = d + mins(c) * 60; close_utc -= TZO(tz, close_utc) * 3600
        if pos:
            i0 = pos[3]; i1 = bisect.bisect_left(T, close_utc)
            for q in range(i0, i1):
                if L[q] <= pos[1]: trades.append((pos[4], q, "stop")); pos = None; break
                if H[q] >= pos[2]: trades.append((pos[4], q, "target")); pos = None; break
            if pos is None:
                q = trades[-1][1]; last_exit_day = ToLocal(tz, int(T[q])) // 86400 * 86400
            else: pos = (pos[0], pos[1], pos[2], i1, pos[4])
        if j < 200 or d < start: continue
        sig = cl[j] < cl[j - 1] and cl[j - 1] < cl[j - 2] and cl[j - 2] < cl[j - 3] and cl[j] > cl[j - 199:j + 1].mean()
        if not sig or pos or last_exit_day == d: continue
        atr = np.mean([max(hi[q] - lo[q], abs(hi[q] - cl[q - 1]), abs(lo[q] - cl[q - 1])) for q in range(j - 13, j + 1)])
        i = bisect.bisect_left(T, close_utc)
        if i >= len(T) or T[i] - close_utc > 15 * 60: continue
        ent = O[i]; pos = (ent, ent - 3 * atr, ent + tpm * atr, i, d)
    return [(str(dt.datetime.fromtimestamp(a, UTC).date()), str(dt.datetime.fromtimestamp(ToLocal(tz, int(T[q])), UTC).date()), w) for a, q, w in trades]

if __name__ == "__main__":
    ok = check_clock(); allpass = ok
    tot = {"same_entry": 0, "ref": 0, "ea": 0, "same_exit": 0}
    for name in IX:
        df = LD.load(IX[name][0]); D = daily(name, df)
        allpass &= audit(name, df)
        yc = yahoo_check(name, D); allpass &= (yc is not False); time.sleep(3)
        for rule, tpm in (("down3q", 0.3), ("down3", 0.8)):
            R, _ = reference(name, D, rule); E = ea_port(name, df, tpm)
            re = {a for a, b, w in R}; ee = {a for a, b, w in E}
            rx = {(a, b) for a, b, w in R}; ex = {(a, b) for a, b, w in E}
            tot["ref"] += len(R); tot["ea"] += len(E); tot["same_entry"] += len(re & ee); tot["same_exit"] += len(rx & ex)
            wr = sum(w == "target" for a, b, w in R) / max(1, len(R)); we = sum(w == "target" for a, b, w in E) / max(1, len(E))
            say(f"   {name} TP{tpm}: paper {len(R)} trades (win {wr*100:.0f}%), EA {len(E)} (win {we*100:.0f}%), same entry day {len(re & ee)}, same entry+exit day {len(rx & ex)}"
                + (f" | paper only {sorted(re - ee)[:4]} EA only {sorted(ee - re)[:4]}" if re ^ ee else ""))
    say(f"\nTOTAL: paper {tot['ref']} trades, EA port {tot['ea']}, same entry day {tot['same_entry']}, same entry and exit day {tot['same_exit']}")
    say("DATA CHECKS " + ("ALL PASSED" if allpass else "HAD A FAILURE (see above)"))
    open("/home/user/ta3/ta_mirror_result.txt", "w").write("\n".join(OUT) + "\n")

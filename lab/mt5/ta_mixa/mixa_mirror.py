#!/usr/bin/env python3
"""MIX A EA mirror check (tradingagents only).
REFERENCE = robust_dip_paper.py bot() itself (rules wr10, down3q, down3, tom; mixA_paper.py notionals), its yahoo() swapped for
            cash-session daily bars built from the same CFD minute data (zoneinfo clock). START = 2024-01-02.
EA PORT   = Python port of TA_MixA_EA.mq5: its own clock functions, M30 cash-session bars (>= 60% of bars), signals, ATR14,
            decisions at the first minute at/after the cash close: close-based exits (wr10 close > prior high, TOM RSI2 > 65) for
            orders opened before today, then entries; broker TP/stop on CFD minute bars 24h (stop first inside one minute);
            no entry while open or on a local day the slot's order closed.
Same data for both: histdata 1-min CFD (Athens-7h -> UTC, audited below). $ = paper notional per trade, paper spread cost."""
import sys, os, json, time, urllib.request, urllib.parse, importlib.util, bisect, datetime as dt, numpy as np, pandas as pd
from zoneinfo import ZoneInfo
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import load as LD
TA = "/mnt/project-files/tradingagents-lab/robust_dip_paper/robust_dip_paper.py"
UTC = dt.timezone.utc; START = "2024-01-02"
IX = {"US500": ("SPXUSD", "America/New_York", 1, 930, 1600, "^GSPC", "US500"), "USTEC": ("NSXUSD", "America/New_York", 1, 930, 1600, "^NDX", "USTEC"),
      "UK100": ("UKXGBP", "Europe/London", 2, 800, 1630, "^FTSE", "UK100"), "JP225": ("JPXJPY", "Asia/Tokyo", 4, 900, 1530, "^N225", "JP225"),
      "FR40": ("FRXEUR", "Europe/Paris", 3, 900, 1730, "^FCHI", "FR40")}
NOT = {'US500': 1027, 'USTEC': 1353, 'UK100': 730, 'JP225': 1200, 'FR40': 485}
MIX = [('wr10', 'US500'), ('down3q', 'US500'), ('down3', 'USTEC'), ('down3', 'UK100'), ('down3', 'JP225'), ('down3', 'FR40'), ('tom', 'US500')]
TPM = {'wr10': 0.8, 'down3q': 0.3, 'down3': 0.8, 'tom': None}
OUT = []
def say(*a): s = " ".join(map(str, a)); print(s, flush=True); OUT.append(s)
def imp(n, p): sp = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m
import time as _t
def g(t): return _t.gmtime(t)
def MakeDate(y, m, d): return int(dt.datetime(y, m, d, tzinfo=UTC).timestamp())
def dow(t): return (g(t).tm_wday + 1) % 7
def NthSunday(y, m, n): t = MakeDate(y, m, 1); return t + ((7 - dow(t)) % 7 + 7 * (n - 1)) * 86400
def LastSunday(y, m): e = (MakeDate(y + 1, 1, 1) if m == 12 else MakeDate(y, m + 1, 1)) - 86400; return e - dow(e) * 86400
def EUS(u): y = g(u).tm_year; return LastSunday(y, 3) + 3600 <= u < LastSunday(y, 10) + 3600
def USS(u): y = g(u).tm_year; return NthSunday(y, 3, 2) + 7 * 3600 <= u < NthSunday(y, 11, 1) + 6 * 3600
def TZO(tz, u): return {1: -4 if USS(u) else -5, 2: 1 if EUS(u) else 0, 3: 2 if EUS(u) else 1, 4: 9}[tz]
def ToLocal(tz, u): return u + TZO(tz, u) * 3600
def check_clock():
    bad = 0
    for name, (_, tzn, tz, *_r) in IX.items():
        Z = ZoneInfo(tzn)
        for h in range(0, 7 * 366 * 24):
            u = MakeDate(2024, 1, 1) + h * 3600
            if TZO(tz, u) * 3600 != dt.datetime.fromtimestamp(u, UTC).astimezone(Z).utcoffset().total_seconds(): bad += 1
    say(f"EA clock (NY, London, Paris, Tokyo) vs tz database, every hour 2024-2030: {bad} differences"); return bad == 0
def mins(hhmm): return hhmm // 100 * 60 + hhmm % 100
def audit(name, df):
    hd, tzn, tz, o, c, ysym, _ = IX[name]; Z = ZoneInfo(tzn); ok = True
    loc = df.index.tz_convert(Z); mm = loc.hour * 60 + loc.minute
    r = pd.Series(np.abs(np.diff(np.log(df.c.values), prepend=np.nan)), index=df.index)
    lon = df.index.tz_convert("Europe/London"); ny = df.index.tz_convert("America/New_York")
    off = lambda x: (x.tz_localize(None) - df.index.tz_localize(None)) / pd.Timedelta(hours=1)
    lab = np.where((off(ny) == -4) & (off(lon) == 0), "mismatch", np.where(off(loc) != off(loc).min(), "summer", "winter")) if name != "JP225" else np.where((off(ny) == -4) & (off(lon) == 0), "mismatch", np.where(off(ny) == -4, "summer", "winter"))
    res = []
    for p in ("winter", "summer", "mismatch"):
        nyhm = ny.hour * 100 + ny.minute
        m = (lab == p) & (loc.weekday < 5) & ~np.isnan(r.values) & ~((nyhm >= 1800) & (nyhm < 1805))
        s = r[m].groupby(mm[m]).mean(); top = [int(x) for x in s.sort_values(ascending=False).index[:4]]
        good = mins(o) in top[:3] or (mins(o) + 1) in top[:2]
        ok &= good; res.append(f"{p}: top local minutes {[f'{t//60:02d}:{t%60:02d}' for t in top]}")
    say(f"{'PASS' if ok else 'FAIL'} {name} ({hd}) cash-open spike at {o//100:02d}:{o%100:02d} local in winter/summer/mismatch weeks 2024-26 | " + "; ".join(res))
    return ok
def daily(name, df):
    hd, tzn, tz, o, c, *_ = IX[name]; Z = ZoneInfo(tzn); loc = df.index.tz_convert(Z); mm = loc.hour * 60 + loc.minute
    m = (mm >= mins(o)) & (mm < mins(c)); x = df[m].assign(day=pd.DatetimeIndex(loc[m].date))
    D = x.groupby("day").agg(high=("h", "max"), low=("l", "min"), close=("c", "last"), n=("c", "size"))
    return D[D.n >= 0.6 * (mins(c) - mins(o))]
def yahoo_check(name, D):
    ysym = IX[name][5]
    u = f"https://query2.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(ysym)}?period1=1704067200&period2=1796400000&interval=1d"
    r = None
    for k in range(4):
        try: r = json.load(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=30))["chart"]["result"][0]; break
        except Exception: time.sleep(15 + 10 * k)
    if r is None: say(f"  (Yahoo {ysym} not reachable)"); return False
    idx = pd.to_datetime(np.array(r["timestamp"]) + r["meta"].get("gmtoffset", 0), unit="s").normalize()
    Y = pd.Series(r["indicators"]["quote"][0]["close"], index=idx).dropna()
    j = D.close.to_frame().join(Y.rename("y"), how="inner")
    a = (np.sign(j.close.diff()) == np.sign(j.y.diff()))[1:].mean(); e = (j.close / j.y - 1).abs()
    say(f"{'PASS' if a > 0.9 else 'FAIL'} {name}: CFD cash-close up/down days agree with official {ysym} on {a*100:.1f}% of {len(j)-1} days (level gap median {e.median()*100:.2f}%)")
    return a > 0.9
P = imp("rdp", TA); P.START = START
def reference(name, D, rule):
    P.yahoo = lambda sym: D[["high", "low", "close"]].copy()
    x = P.bot(name, IX[name][5], P.MK[IX[name][6]][1], rule=rule, notional=NOT[name])
    return [(t["opened"], t["closed"], t["why"], t["pnl"]) for t in x["trades"]]
def ea_port(name, df, rule):
    hd, tzn, tz, o, c, *_ = IX[name]; costp = P.MK[IX[name][6]][1]; tpm = TPM[rule]
    T = df.index.as_unit("s").asi8; O, H, L = df.o.values, df.h.values, df.l.values
    m30 = df.resample("30min").agg({"o": "first", "h": "max", "l": "min", "c": "last"}).dropna(); t30 = m30.index.as_unit("s").asi8
    loc = np.array([ToLocal(tz, int(t)) for t in t30]); mm = (loc % 86400) // 60; dd = loc - loc % 86400
    ins = (mm >= mins(o)) & (mm < mins(c)); need = int(np.ceil(0.6 * (mins(c) - mins(o)) / 30)); S = {}
    for d, h, l, cc in zip(dd[ins], m30.h.values[ins], m30.l.values[ins], m30.c.values[ins]):
        e = S.get(d)
        if e is None: S[d] = [h, l, cc, 1]
        else: e[0] = max(e[0], h); e[1] = min(e[1], l); e[2] = cc; e[3] += 1
    days = [d for d in sorted(S) if S[d][3] >= need]; cl = np.array([S[d][2] for d in days]); hi = np.array([S[d][0] for d in days]); lo = np.array([S[d][1] for d in days])
    start = int(pd.Timestamp(START, tz="UTC").timestamp()); trades = []; pos = None; last_exit_day = None
    def rsi2(j):
        ag = al = 0.0
        for q in range(max(1, j - 300), j + 1):   # EA uses ~235 sessions; EWM alpha 0.5 forgets in ~20 steps
            ch = cl[q] - cl[q - 1]; gg, ll = max(ch, 0), max(-ch, 0)
            if q == max(1, j - 300): ag, al = gg, ll
            else: ag, al = .5 * gg + .5 * ag, .5 * ll + .5 * al
        return (100 if ag > 0 else -1) if al == 0 else 100 - 100 / (1 + ag / al)
    def close_px(q, px): return pos[5] * (px - pos[0]) - pos[5] * costp * px
    for j in range(len(days)):
        d = days[j]; close_utc = d + mins(c) * 60; close_utc -= TZO(tz, close_utc) * 3600
        i1 = bisect.bisect_left(T, close_utc)
        if pos and tpm is not None:
            for q in range(pos[3], i1):
                if L[q] <= pos[1]: trades.append((pos[4], q, "stop", close_px(q, pos[1]))); pos = None; break
                if H[q] >= pos[2]: trades.append((pos[4], q, "target", close_px(q, pos[2]))); pos = None; break
            if pos is None: last_exit_day = ToLocal(tz, int(T[trades[-1][1]])) // 86400 * 86400
            else: pos = pos[:3] + (i1,) + pos[4:]
        if j < 200: continue
        ok_min = i1 < len(T) and T[i1] - close_utc <= 15 * 60
        if pos and pos[4] != d and ok_min:   # close-based exits
            ex = (rule == 'wr10' and cl[j] > hi[j - 1]) or (rule == 'tom' and rsi2(j) > 65)
            if ex:
                trades.append((pos[4], i1, "close rule", close_px(i1, O[i1]))); pos = None; last_exit_day = d
        if d < start: continue
        atr = np.mean([max(hi[q] - lo[q], abs(hi[q] - cl[q - 1]), abs(lo[q] - cl[q - 1])) for q in range(j - 13, j + 1)])
        up = cl[j] > cl[j - 199:j + 1].mean()
        if rule == 'tom': sig = dt.datetime.fromtimestamp(d, UTC).day >= 25 and cl[j] < cl[j - 1] < cl[j - 2]
        elif rule == 'wr10':
            hh, ll_ = hi[j - 9:j + 1].max(), lo[j - 9:j + 1].min(); sig = up and hh > ll_ and (hh - cl[j]) / (hh - ll_) * -100 < -80
        else: sig = up and cl[j] < cl[j - 1] < cl[j - 2] < cl[j - 3]
        if not sig or pos or last_exit_day == d or not ok_min: continue
        ent = O[i1]; qty = NOT[name] / ent
        pos = (ent, ent - 3 * atr, ent + (tpm or 0) * atr, i1, d, qty)
    return [(str(dt.datetime.fromtimestamp(a, UTC).date()), str(dt.datetime.fromtimestamp(ToLocal(tz, int(T[q])), UTC).date()), w, round(p, 2)) for a, q, w, p in trades]
if __name__ == "__main__":
    allpass = check_clock(); tot = dict(ref=0, ea=0, se=0, sx=0, pr=0.0, pe=0.0); rows = []
    for name in IX:
        df = LD.load(IX[name][0]); D = daily(name, df)
        allpass &= audit(name, df[df.index >= "2024-01-01"]); allpass &= yahoo_check(name, D); time.sleep(2)
        for rule, n in MIX:
            if n != name: continue
            R = reference(name, D, rule); E = ea_port(name, df, rule)
            re_ = {a for a, *_ in R}; ee = {a for a, *_ in E}; rx = {(a, b) for a, b, *_ in R}; ex = {(a, b) for a, b, *_ in E}
            pr = sum(x[3] for x in R); pe = sum(x[3] for x in E)
            tot['ref'] += len(R); tot['ea'] += len(E); tot['se'] += len(re_ & ee); tot['sx'] += len(rx & ex); tot['pr'] += pr; tot['pe'] += pe
            say(f"   {name} {rule}: paper {len(R)} trades ${pr:.0f} (win {sum(x[3]>0 for x in R)/max(1,len(R))*100:.0f}%), EA port {len(E)} ${pe:.0f} (win {sum(x[3]>0 for x in E)/max(1,len(E))*100:.0f}%), "
                f"same entry day {len(re_ & ee)}, same entry+exit day {len(rx & ex)}" + (f" | paper only {sorted(re_ - ee)[:5]} EA only {sorted(ee - re_)[:5]}" if re_ ^ ee else ""))
            for x in R: rows.append(dict(src='paper', bot=f"{name} {rule}", opened=x[0], closed=x[1], why=x[2], pnl=x[3]))
            for x in E: rows.append(dict(src='ea_port', bot=f"{name} {rule}", opened=x[0], closed=x[1], why=x[2], pnl=x[3]))
    yrs = (pd.Timestamp('2026-11-13') - pd.Timestamp(START)).days / 365.25
    say(f"\nTOTAL {START} to 2026-11-13: paper {tot['ref']} trades ${tot['pr']:.0f} (${tot['pr']/yrs:.0f}/yr), EA port {tot['ea']} trades ${tot['pe']:.0f} (${tot['pe']/yrs:.0f}/yr); "
        f"same entry day {tot['se']}, same entry and exit day {tot['sx']}")
    say("DATA CHECKS " + ("ALL PASSED" if allpass else "HAD A FAILURE (see above)"))
    od = sys.argv[1] if len(sys.argv) > 1 else "/home/user/mixa"
    open(f"{od}/mixa_mirror_result.txt", "w").write("\n".join(OUT) + "\n"); pd.DataFrame(rows).to_csv(f"{od}/mixa_mirror_trades.csv", index=False)

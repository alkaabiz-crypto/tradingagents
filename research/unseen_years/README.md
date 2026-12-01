# 10,000 AED 6-bot DCA plan (U, I, T, W, D, V) on years and markets it never saw - Dec 1, 2026

Bots unchanged (same signals, filters, steps, lots, TP/stop, exits, Exness costs scaled to each day's price level, $ at today's price).
Engine: the same basket engine (eng2.run2, spread/slip per bar = eng2v.py) fed with DAILY bars split into 4 sub-bars
(open -> first extreme -> second extreme -> close, plus a decision bar at the close). Only daily data exists before 2012.
Path order tested three ways (natural: up day O-L-H-C, down day O-H-L-C; low-first; high-first) to bound the intraday unknown.

Data: Yahoo daily ^GSPC (US500), ^NDX (USTEC), ^VIX, ^DJI, ^RUT, ^GDAXI (DAX from 1994: earlier bars have no high/low).
Checks: daily returns vs ETFs (SPY 0.976, QQQ 0.972, DIA 0.980, IWM 0.983 correlation, best at lag 0; EWG 0.73 due to currency/timing).
Daily closes have no intraday time-zone/DST exposure. Caveat: pre-2000s index "opens" are often the prior close (stale), so the
first sub-bar is less realistic in those years.

Calibration (calib.py), 2012-2026 daily replay vs the minute backtest: yearly P&L correlation I 0.82, W 0.81, D 0.83, but U 0.23,
T 0.19, V -0.22, and the daily replay earns less (plan ~$250-456/yr vs ~$850/yr minute). So absolute numbers are pessimistic;
the fair comparison is 1990-2011 vs 2012-2026 under the SAME daily replay.

## 1990-2011 vs 2012-2026, same daily replay (per year $ / worst drop)
| Bot | 1990-2011 (natural / low-first / high-first) | 2012-2026 (natural / low-first / high-first) | Verdict |
|---|---|---|---|
| U USTEC %R5 | -77/-2073, -52/-1795, -7/-817 | -15/-786, +1/-635, +24/-463 | FAIL |
| I US500 IBS | +75/-202, +139/-181, +54/-250 | +82/-301, +140/-301, +82/-301 | PASS (only one) |
| T US500 IBS<0.1 | -6/-648, +42/-529, +19/-541 | +5/-521, +36/-497, +82/-326 | FAIL |
| W Turnaround Tue | -21/-737, +25/-467, +34/-296 | +76/-178, +116/-150, +135/-150 | FAIL (drop) |
| D US500 2-signal dip | +26/-372, +84/-256, +12/-449 | +91/-232, +134/-183, +93/-232 | BORDERLINE (drop over $300 in 2 of 3) |
| V USTEC VIX reversal | -9/-339, +13/-274, -11/-372 | +10/-280, +29/-259, +25/-259 | FAIL |
| PLAN (6 bots) | -12/-2516, +250/-1247, +101/-2029; 8-12 losing years of 20 | +249/-900, +456/-673, +441/-704; 2-3 losing of 15 | FAIL: drop far over the -$700 kill |

## Similar markets (same notional as the original bot, cost scaled by price), plan per year / worst drop
- US30 1993-2026: natural -116/yr, drop -6,323; low-first +107/yr, drop -2,480. I and D positive; U, T, V negative.
- Russell 1990-2026: every bot negative; plan drop -11,900 to -20,200.
- DAX 1994-2026: natural -142/yr, drop -5,510; low-first +222/yr, drop -2,267. I, D, W, V positive in low-first only.

Conclusion: the 6-bot plan does not hold on unseen years or similar markets. Only I (US500 IBS<0.2) holds in 1990-2011 with a
drop under $300 in every path variant (and is positive on US30). Real money is NOT advised for the 6-bot plan.

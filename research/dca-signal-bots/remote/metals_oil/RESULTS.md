# Quick-profit DCA search: gold, silver, USOIL, UKOIL

Data: histdata 1-minute, 2012-01 to 2026-11-13. Exness Standard costs and min lots, today's-price sizing (lib.py).
Run: `quickopt.py P 3000 L`, `quickval.py P 12 L`, `quickwf.py P 0 L`, L = ibs,ibs10,low5,low10,rsi2,rsi3,down3,connorsR3,wr2,wr10,candle_rev_trend,ibs_rsi2.
Pass rule: quickval PASS==True, 2024+ profit > 0, drop <= $300 in both periods.

## Data audit (audit.py)
| Market | Audit | Note |
|---|---|---|
| XAUUSD (Gold) | PASS | return corr vs GC=F 0.99, 08:30 spike, 17:00 break OK |
| XAGUSD (Silver) | PASS | corr vs SI=F 0.994 |
| WTIUSD (USOIL) | FAIL | corr_all 0.42 (Apr-2020 negative price), weak 08:30 spike x1.4-1.5. histdata has no WTIUSD for 2024-01 to 2026-05 (downloads are empty), so 2024+ is only Jun-Nov 2026 |
| BCOUSD (UKOIL) | FAIL | corr 0.93 is fine; fails only the 08:30 spike test (x1.3-1.5; oil news is 10:30 EIA, not 08:30) |

Oil was not searched: the rule is to use only markets that pass the audit.

## Passers: Gold only (3 of 12 validated)
Cfg = (signal, dir, win, step, stepm, ne, am, tp, stop, exit, addm, filt). All are long, IBS signal, close at end of day.

| # | Cfg | 2012-23 $ / drop / win | 2024+ $ / drop / win | Neigh |
|---|---|---|---|---|
| G1 | (ibs, long, once, 0.4, 1.5, 1, 1.5, 0.3, 0.0, eod, 0, none) | 767 / 116 / 64% (248 trades) | 909 / 248 / 68% (79) | 8/8 |
| G2 | (ibs, long, once, 0.4, 1.5, 3, 2.0, 0.3, 1.0, eod, 0, none) | 767 / 116 / 64% | 1038 / 265 / 68% | 7/7 |
| G3 | (ibs, long, once, 0.4, 1.0, 3, 1.0, 0.1, 3.0, eod, 1, none) | 468 / 99 / 77% (250) | 430 / 206 / 89% (79) | 6/6 |

Yearly $ (12..26):
- G1: 12:1 13:-32 14:2 15:17 16:84 17:63 18:54 19:172 20:211 21:4 22:84 23:109 24:88 25:479 26:342
- G2: same as G1 except 25:608
- G3: 12:-25 13:-20 14:4 15:14 16:31 17:35 18:50 19:136 20:116 21:-6 22:57 23:78 24:69 25:212 26:149

All three beat coin-flip and random-day baselines in both periods, stay positive at spread x1.5/x2, no random week drops more than $300, 1-year random starts positive 88-90%.

Cautions: G1 and G2 are the same bot in 2012-23 (the extra entries and stop never trigger there). Much of the profit is 2025-26 (the gold rally); 2012-13 lost money. Win rate is 64-77% before 2024, so "high win rate" holds best for G3 (tp 0.1 ATR).

Walk-forward (pick on 2012-19, test 2020-26): top-20 picks had 2020-26 profit median $739, min $218 (all positive), but only 60% kept drop <= $300. All-config median $190. G1 (id 2369) and G2 (id 286) are in that top 20: 2020-26 $1316 dd 248 and $1445 dd 265.

## Silver: no passers
0 of 12 passed. Good 2012-23 configs blew past $300 drop in 2024+ (e.g. wr2 eod dd $1108). Walk-forward: 2020-26 median -$71, only 10% kept drop <= $300.

## USOIL, UKOIL: not tested (audit failed)

# DCA quick-exit search: 10 more FX pairs and Brent oil (Nov 30 2026)

Engine: copy of the DCA research engine (`code/`). Only changes: `Pool(3)`, new `CFG`/`COST` entries, and new audit anchors in `audit.py`.
Data: histdata.com 1-minute bars, 2012-01 to 2026-11-13 (AUDJPY starts 2012-10). Decision time 16:30 NY for FX, 14:25 NY for Brent.
Costs: Exness Standard typical spreads + slippage, 0.01 min lot, 100000 units/lot. P&L is converted to USD at Nov-2026 rates
(USDJPY 159.70, USDCAD 1.4269, USDCHF 0.8388, GBPUSD 1.3210, AUDUSD 0.6773). Every basket is sized at today's price. Swaps are not modelled (swap-free account).

## Data audit (`logs/audit_*.txt`)

| Market | News anchor | Lag-0 profile | Yahoo daily check | PASS |
|---|---|---|---|---|
| USDCAD | 08:30 NY x3.4 / x4.7 | 0.948 | London-day lag+1 0.986 (win 0.98 / sum 0.987) | yes |
| USDCHF | 08:30 NY x2.7 / x3.9 | 0.894 | 0.991 (0.997 / 0.991) | yes |
| NZDUSD | 08:30 NY x2.8 / x4.8 | 0.823 | 0.979 (0.991 / 0.978) | yes |
| EURJPY | 08:30 NY x2.1 / x2.5 | 0.817 | 0.983 (0.998 / 0.973) | yes |
| GBPJPY | 08:30 NY x1.9 / x2.3 | 0.870 | 0.976 (0.997 / 0.956) | yes |
| AUDJPY | 08:30 NY x2.1 / x3.1 | 0.665 | 0.976 (0.998 / 0.965) | yes |
| EURAUD | 08:30 NY x2.0 / x2.3 | 0.714 | 0.981 (0.997 / 0.979) | yes |
| EURGBP | 08:30 NY fails (x1.6 Jan). UK-data anchor: 09:30 London 2014-17 x3.2/x4.1, 07:00 London 2019-23 x2.8/x4.0, exact minute | 0.950 | 0.982 (0.997 / 0.970) | yes (UK anchor) |
| GBPAUD | 08:30 NY fails (x1.7 Jan). UK anchor: 09:30 London x2.8/x3.7, 07:00 London x2.0/x2.7 | 0.766 | 0.978 (0.996 / 0.971) | yes (UK anchor) |
| EURCHF | 08:30 NY fails (x1.5 Jan). No Swiss/EU anchor spiked (all < x1.6) | 0.767 | 0.987 | **no, skipped** |
| BCOUSD (UKOIL) | EIA Wednesday 10:30 NY: Wed vs other weekdays x3.1 (Jan) / x3.3 (Jul), peak 10:30, x1.0-1.1 at +-60 min | 0.762 | BZ=F 14:30 close corr 0.931 (win 0.932 / sum 0.956), shift +-1 ~0 | yes |
| WTIUSD (USOIL) | EIA x3.1 / x3.5 passes | 0.964 | CL=F corr_all 0.42 (the 2024-01..2026-05 gap and Apr-2020 negative print) | **no, skipped** |

WTIUSD: histdata gives no file for 2024, 2025 or 2026-01..05 (the download page has an empty token; retried yearly and monthly). WTI skipped.
FX Yahoo check: Yahoo FX daily bars are dated by the London day, so London-day closes are compared at lags -2..2. Lag +1 must be best in winter and summer (as for the EURUSD reference, which passes the same test: 0.990 / 0.997 / 0.988).

## Results

The 9 fixed paper rules (portall A,B,U,I,T,W,D,Q,L): **0 pass on every market**.

quickopt 2500 random configs per market, signals ibs, ibs10, low5, low10, rsi2, rsi3, down3, connorsR3, wr2, wr10, candle_rev_trend, ibs_rsi2, turn_tue, fri_dip; top 12 go to quickval.

| Market | quickval PASS | quickwf: top-20 picked on 2012-19, 2020-26 median (min) |
|---|---|---|
| BCOUSD | 0/12 | +161 (-461) |
| USDCAD | 0/12 | -15 (-486) |
| USDCHF | 2/12 | +105 (-516) |
| NZDUSD | 0/12 | -14 (-127) |
| EURJPY | 0/12 | +153 (-391) |
| GBPJPY | 1/12 | -41 (-964) |
| EURGBP | 1/12 | +106 (-113) |
| AUDJPY | 0/12 | +28 (-687) |
| EURAUD | 3/12 | +163 (-234) |
| GBPAUD | 1/12 | +125 (-268) |

### Passers
cfg = (signal, dir, window, step ATR, step mult, extra adds, add mult, TP ATR, stop ATR, exit, add mode, filter). "pre" = 2012-23, "post" = 2024-01 to 2026-11-13. All passers had 0% of random weeks with a drop > $300.
fri_dip only gives long signals, so "both" means long only.

| # | Market | cfg | pre $ / drop / trades / win | post $ / drop / trades / win | spread x1.5/x2 pre; post | 1-yr random starts | neigh | walk-forward 2012-19 / 2020-26 |
|---|---|---|---|---|---|---|---|---|
| 1 | USDCHF | fri_dip, both, once, 0.10, 1.0, 2, 2.0, 0.15, 0, nextopen, 1, none | 375 / 49 / 117 / 95% | 93 / 19 / 22 / 100% | 325/324; 92/92 | 82% pos, worst -25, max drop 49 | 8/8 | $242 dd49 / $227 dd19 |
| 2 | USDCHF | fri_dip, long, once, 0.15, 1.0, 1, 1.5, 0.2, 1.5, nextopen, 1, none | 225 / 23 / 117 / 85% | 61 / 10 / 22 / 91% | 183/176; 60/59 | 75%, -15, 21 | 11/11 | $122 dd23 / $164 dd12 |
| 3 | GBPJPY | fri_dip, both, day, 0.15, 1.0, 1, 1.5, 0.15, 1.5, sigoff, 1, calm | 608 / 219 / 680 / 93% | 325 / 54 / 184 / 93% | 524/343; 317/278 | 75%, -162, 219 | 10/11 | $192 dd219 / $742 dd93 |
| 4 | EURGBP | candle_rev_trend, both, day, 0.25, 1.0, 3, 1.5, 0.2, 3.0, sigoff, 1, none | 645 / 201 / 262 / 92% | 149 / 56 / 60 / 92% | 634/580; 147/142 | 82%, -73, 201 | 5/9 | $314 dd201 / $480 dd77 |
| 5 | EURAUD | ibs10, long, once, 0.15, 1.0, 3, 2.0, 0.1, 1.5, nextopen, 1, none | 397 / 79 / 157 / 97% | 45 / 64 / 36 / 97% | 385/332; 47/46 | 100%, +1, 79 | 8/8 | $276 dd46 / $165 dd79 |
| 6 | EURAUD | fri_dip, both, once, 0.10, 1.0, 2, 2.0, 0.15, 0, nextopen, 1, none | 361 / 102 / 145 / 90% | 123 / 22 / 26 / 100% | 261/230; 121/120 | 85%, -80, 102 | 8/8 | $222 dd102 / $262 dd37 |
| 7 | EURAUD | ibs_rsi2, both, once, 0.10, 1.5, 2, 1.5, 0.1, 1.0, nextdec, 1, none | 363 / 103 / 311 / 96% | 99 / 26 / 75 / 99% | 208/101; 102/84 | 75%, -60, 86 | 9/9 | $138 dd103 / $325 dd40 |
| 8 | GBPAUD | low5, long, day, 0.4, 1.0, 3, 1.0, 0.2, 1.0, sigoff, 1, none | 488 / 116 / 428 / 93% | 118 / 53 / 91 / 95% | 498/373; 83/121 | 78%, -62, 116 | 8/8 | $293 dd116 / $313 dd66 |

Yearly $ (2026 to Nov 13):
1. USDCHF fri_dip a: 12:0 13:-25 14:34 15:103 16:38 17:46 18:7 19:32 20:0 21:58 22:63 23:13 24:49 25:11 26:33
2. USDCHF fri_dip b: 12:0 13:-15 14:16 15:65 16:25 17:29 18:-8 19:4 20:0 21:34 22:57 23:12 24:23 25:13 26:25
3. GBPJPY fri_dip: 12:-24 13:86 14:68 15:-149 16:13 17:123 18:37 19:39 20:109 21:80 22:192 23:35 24:138 25:137 26:50
4. EURGBP candle_rev_trend: 12:7 13:71 14:54 15:23 16:138 17:-72 18:62 19:31 20:146 21:34 22:108 23:44 24:32 25:96 26:21
5. EURAUD ibs10: 12:7 13:40 14:43 15:73 16:12 17:26 18:64 19:12 20:44 21:12 22:4 23:60 24:1 25:44 26:0
6. EURAUD fri_dip: 12:1 13:15 14:58 15:48 16:-77 17:59 18:61 19:57 20:25 21:22 22:30 23:58 24:28 25:94 26:0
7. EURAUD ibs_rsi2: 12:11 13:-5 14:46 15:68 16:58 17:-29 18:1 19:-13 20:47 21:62 22:61 23:52 24:9 25:74 26:17
8. GBPAUD low5: 12:17 13:26 14:27 15:74 16:0 17:21 18:-12 19:136 20:50 21:-3 22:44 23:104 24:24 25:94 26:0

Notes: small-money bots ($10-140 a year at 0.01 base lot). 5 of 8 passers are Friday-dip longs (buy Friday close after a down day in an
up-trend). That is one idea showing up in three pairs, not 5 independent edges. GBPJPY's whole-market walk-forward is negative (median -41),
so its passer is the weakest. EURGBP #4 passed neighbours only 5/9, the minimum. EURAUD #5 traded nothing in 2026.

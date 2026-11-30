# Quick-profit DCA search: FX majors and crypto (Nov 30 2026)

Code: `research/dca-signal-bots/code/` (quickopt / quickval / quickwf, unchanged). Candle library from branch
`claude/project-thread-sju07f` @ 8547aa5. Exness Standard costs and 0.01 min lots from `lib.COST`; every basket is sized at today's price.
Swaps are **not** modelled (matters most for crypto CFDs held overnight).

Data: histdata.com 1-minute EURUSD/GBPUSD/USDJPY/AUDUSD 2012-01 to 2026-11-13 (New York time with DST, converted to UTC).
Binance spot 1-minute BTCUSDT/ETHUSDT 2019-01 to 2026-10 (UTC). "pre" = 2012-23 for FX, 2019-23 for crypto; "post" = 2024-01 to the end of the data.

Search: 3000 random configs per market, signals ibs, ibs10, low5, low10, rsi2, rsi3, down3, connorsR3, wr2, wr10, candle_rev_trend, ibs_rsi2;
TP 0.1-0.3 ATR; exits nextopen / eod / 2day / nextdec / sigoff. The top 12 by pre profit/drop went through quickval.

## Data audit (`audit.py`, log in `audit_fxc.txt`)

| Market | Time checks (08:30 NY spike Jan+Jul, lag-0 profile) | Yahoo close check | audit PASS |
|---|---|---|---|
| EURUSD | pass (x3.0 / x4.2, lag0 0.944) | fail (winter corr -0.02, summer 0.88) | False |
| GBPUSD | pass (x2.3 / x3.3, lag0 0.948) | fail (0.01 / 0.75) | False |
| USDJPY | pass (x3.6 / x5.4, lag0 0.814) | fail (0.03 / 0.78) | False |
| AUDUSD | pass (x2.9 / x4.9, lag0 0.738) | fail (-0.01 / 0.78) | False |
| BTC | n/a (UTC, 24/7) | pass 0.996 | True |
| ETH | n/a | pass 0.996 | True |

The FX audit fails only on the Yahoo close comparison. Yahoo FX daily bars are stamped at London midnight, so the audit's date
labels are off by a day for part of the year. `fx_yahoo_check.py` labels Yahoo by London date and compares it with our
London-day closes. At lag +1 (Yahoo's "close" of day D is the price at the start of D) the correlation is 0.98-0.99, with winter 0.997-0.999 and summer 0.97-0.99, for all 4 pairs
(`audit_fx_yahoo_check.txt`). The minute timestamps are correct. All 6 markets were used.

## Passers (quickval PASS, 2024+ profit > 0, drop <= $300 in both periods)

cfg = (signal, dir, window, step ATR, step mult, extra adds, add mult, TP ATR, stop ATR, exit, add mode, filter)

| # | Market | cfg | 2012-23 | 2024+ | spread x1.5 / x2 (pre; post) | weeks with drop >$300 | neighbours | walk-forward 2012-19 / 2020-26 |
|---|---|---|---|---|---|---|---|---|
| 1 | EURUSD | rsi2, both, once, 0.15, 1.5, 2, 1.5, 0.3, 0, 2day, 1, none | $467 dd $75, 196 trades, 86% win | $124 dd $48, 65 trades, 80% | 407/400; 100/94 | 0% | 9/9 | $387 dd75 / $205 dd71 |
| 2 | EURUSD | wr10, long, day, 0.10, 1.5, 3, 2.0, 0.3, 0, nextopen, 0, none | $946 dd $214, 282, 78% | $240 dd $215, 94, 82% | 908/836; 164/65 | 0% | 6/6 | $550 dd180 / $636 dd215 |
| 3 | GBPUSD | low5, both, once, 0.15, 1.0, 2, 2.0, 0.2, 3.0, nextopen, 1, none | $681 dd $146, 266, 87% | $210 dd $44, 64, 94% | 616/601; 215/226 | 0% | 9/9 | $399 dd141 / $492 dd146 |
| 4 | GBPUSD | rsi3, both, day, 0.40, 1.0, 2, 2.0, 0.3, 1.0, 2day, 1, calm | $424 dd $121, 234, 86% | $115 dd $70, 48, 85% | 393/382; 112/123 | 0% | 8/8 | $210 dd121 / $329 dd120 |

Yearly $ (2026 to Nov 13):
1. EURUSD rsi2: 12:26 13:20 14:44 15:85 16:92 17:33 18:29 19:58 20:24 21:-18 22:13 23:61 24:19 25:52 26:53
2. EURUSD wr10: 12:21 13:127 14:41 15:0 16:167 17:16 18:179 19:0 20:158 21:-114 22:0 23:351 24:62 25:130 26:47 (long only, so no trades in down-trend years)
3. GBPUSD low5: 12:25 13:38 14:52 15:50 16:-82 17:169 18:25 19:109 20:47 21:14 22:135 23:86 24:69 25:86 26:56
4. GBPUSD rsi3: 12:4 13:20 14:35 15:-4 16:87 17:23 18:-21 19:66 20:-35 21:37 22:17 23:184 24:15 25:98 26:2

Random 1-year starts: positive in 92% / 68% / 92% / 82% of them. The worst was -$13 / -$135 / -$67 / -$47, and the largest drop was $75 / $215 / $146 / $120.

Quickwf for the whole market: EURUSD top-20 picked on 2012-19 had a 2020-26 median of +$35 (min -$596). For GBPUSD it was +$104 (min -$243). Passer #1 is in EURUSD's top 20.

These are small-money bots. At 0.01 base lot they make about $20-$80 a year. A TP of 0.3 ATR (#1, #2, #4) is the top of the quick-profit range. 2day = 2000 one-minute bars and nextopen = 1000 bars.

## No passers

- **USDJPY**: 0/12. Every candidate failed to beat the coin-flip/random baselines in 2024+. Several were also negative in 2024+.
- **AUDUSD**: 0/12. All failed the 2024+ baseline test. Most were flat or negative in 2024+.
- **BTC**: 0/12. The best were down3 long, 2day, TP 0.1-0.15 ATR: pre $470-513, post $153-280, 97-98% win. Their 2024+ profit did not beat the coin-flip
  baseline, because long dips made money in any rising market. Whole-market walk-forward: 2020-26 median -$791, no top-20 config kept drop <= $300.
- **ETH**: 0/12. Most candidates lost money in 2024+. quickwf could not run because there is not enough data before 2020, so no config qualifies on 2019 alone.

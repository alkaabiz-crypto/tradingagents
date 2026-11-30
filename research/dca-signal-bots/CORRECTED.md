# Signal-led DCA bots: corrected results (Nov 29-30 2026)

Everything in README.md from before Nov 29 21:00 UTC is WRONG. Two bugs were fixed:
1. histdata 1-min timestamps are New York local time WITH daylight saving. Loading them as fixed EST put every
   Mar-Nov bar 1 hour late. Fixed in code/prep.py (`tz_localize('America/New_York')` then UTC).
2. Baskets were sized at each year's price level (S&P 1,400 in 2012), so old drops looked 2-5x too small.
   code/lib.py now scales every basket to today's price (`scl = c_last / c`).

Every market passed code/audit.py before use: 9:30 NY open spike in Jan and Jul, winter-vs-summer intraday profile at
lag 0, gold 17:00 NY break, daily closes vs Yahoo official closes (winter and summer, no +-1 day shift).
STOXX50, AUS200 and HK50 histdata files FAIL the audit and are not used. GER40 Jun 2020 to Dec 2023 is a different index
and is cut out.

Checks for every passer: pick on 2012-23 only, confirm 2024+, beat coin-flip direction and random-day baselines
(8 seeds, mean + 2 sd, both periods), spread x1.5 and x2, 1-week windows with random start hours (no week drops > $300),
40 random 1-year starts, at least half of one-step neighbours pass, worst drop <= $300 at today's prices, Exness Standard
swap-free costs and min lots.

## Key finding: the "calm" filter
Skip new baskets when ATR14/close is in its top 30% of the past 252 days. Results hold for cutoffs from 50% to 80%.
This turns the failing %R(2) DCA into a passer (old %R2: 2012-23 drop $603).

## Passers on paper from Nov 30 (code/dca_paper.py, ledger in tradingagents-lab/dca_paper/)
| Bot | 2012-23 $ / drop | 2024+ $ / drop | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|
| A US500 %R2-80 calm DCA (0.14/0.21/0.32 every .15 ATR, TP .5, stop 3 ATR) | 2178 / 266 | 1055 / 84 | 320 | 418 | 305 |
| B US500 %R2-80 calm 5-day (0.14+0.28 at .6 ATR, 5-day cap) | 1242 / 169 | 504 / 58 | 152 | 214 | 132 |
| U USTEC %R5-90 calm (0.05+0.10 at .6 ATR, TP .3, stop 1.5) | 1195 / 177 | 601 / 124 | 237 | 172 | 189 |
| I US500 IBS long DCA | 1691 / 258 | 670 / 194 | 194 | 274 | 181 |
| T US500 IBS<0.1 all-day DCA | 1198 / 245 | 942 / 97 | 168 | 415 | 282 |
| W US500 Turnaround Tuesday DCA (every year green) | 1305 / 210 | 624 / 79 | 251 | 201 | 121 |
| D US500 2-signal dip DCA (>=2 of 8 dip signals, calm; no losing year) | 1543 / 206 | 663 / 84 | 186 | 285 | 186 |
| L US500 5-day-low DCA | 963 / 157 | 343 / 114 | 124 | 129 | 90 |
| Gold IBS long DCA (weak) | 611 / 87 | 468 / 205 | 27 | 286 | 155 |

Portfolios (code/port2.py, 15-min marked equity, today's prices, 2012-26):
- $300 limit: T + D drop $292, no losing year (2024 +327, 2025 +702, 2026 +472); U + T drop $251 (405/589/471).
- ~10,000 AED: A + U + I + T + W drop $596, no losing year (2024 +1172, 2025 +1519, 2026 +1103).

## Fails (corrected data)
Candle/oil/macro skip-filters (25 rules + walk-forward ML) do not beat random skipping. Brain v2 (gradient boosting on
candle + oil + macro features, retrained yearly) predicts the 2-day move no better than "always up" and fails as an entry.
%R calm and calm re-tunes fail on gold, UK100, JP225, GER40, FRA40, USOIL, UKOIL, silver, BTC, ETH. Gap fades, 1h/4h bars,
EURUSD and other FX fail or are too small. BTC 10-day-low DCA and UK100 Friday-dip pass but earn too little.

## Robustness checks (Nov 30 morning)
- Walk-forward of the selection process (pick on 2012-19 only, test 2020-26): the 2-signal confluence family is the most
  robust (top 20 picks all profitable 2020-26, min +$677, 65% kept the drop under $300). Single-signal dips: 40%; %R: 15%.
  So real drops can be 1.5-3x the backtest drop. Plan for about 2x.
- Monte Carlo (20-day block bootstrap of daily marked equity, 3-year paths), 95th percentile drop: D $183, B $183,
  W $219, U + D $278, U + T $357, T + D $376, A + U + I + T + W $655.
- Basket stop on %R2-80 calm: none/2/3/4 ATR give drops of $695/$430/$266/$314. D now uses a 3 ATR stop (drop $206 -> $168).
- Deciding at 15:25 NY instead of 15:56 keeps every bot profitable, but US500 drops grow 1.5-2x. Enter at the cash close.

## Wider search (Nov 30 afternoon, quick exits: next open / same day / 2-day / signal-off, TP 0.1-0.3 ATR)
Data audit passed for every market used (FRA40 now passes; STOXX50, AUS200, HK50 still fail; histdata oil fails).
- US500: 3 of 16 pass. New paper bot Q "3-signal quick dip" (3+ of 8 dip signals, calm, one 0.14 lot, TP 0.15 ATR):
  2012-23 +$468 drop $104 (92% wins), 2024+ +$196 drop $98 (93% wins). Small but many quick wins. Walk-forward of the
  quick-exit family is weaker than D, so D stays the main pick.
- USTEC 0/16, UK100 0/12, JP225 0/12, GER40 0/12, FRA40 0/12, silver 0/12.
- Gold IBS same-day variants pass (remote/metals_oil/) but are no better than bot G and most profit is 2025-26.

## Rule port to every market (Nov 30, code/portall.py, results/portall/)
The 9 paper rules (A, B, U, I, T, W, D, Q, L), unchanged in ATR units at min lots, on 15 audited markets.
Pass only where they were found: US500 (A, I, W, D; B, L, Q borderline on one baseline with a 2014 start) and USTEC (U).
GER40, UK100, JP225, FRA40, gold, silver, EURUSD, GBPUSD, USDJPY, AUDUSD, BTC, ETH: 0 pass. Most are profitable but
either the drop is too big (USTEC I/T/W, gold, silver, JP225) or they do not beat random days (FX, UK100).
Closest miss: USDJPY D 2-signal dip (2014-23 +$413 drop $135, 2024+ +$151 drop $84) fails only the 2024+ random-day test.

## VIX (Nov 30, code/vixprep.py, vixfilt.py, results/vix/)
Audit: CBOE official VIX closes = Yahoo ^VIX (median diff 0.00 at lag 0, 0.66 at +-1 day). Only the previous day's VIX close is
used for a decision (VIX settles 16:15 NY, after the 15:56 entry).
- VIX filters (level <20/<25/>=20, spike vs 10-day avg, VIX/VIX3M contango/backwardation, VIX RSI2, VIX percentile) on all 16 paper
  bots: 0 beat random skipping in both periods. The calm (ATR) filter already captures it.
- VIX entry signals, quick-exit grid on US500, USTEC, GER40 (+ others): one pass, USTEC "VIX reversal" (VIX > 1.15x 10-day avg,
  then down > 5% next day, USTEC above 200-day): 2012-23 +$502 drop $101 (87/87 won), 2024+ +$197 drop $51 (28/28 won), no
  losing year. Walk-forward: trend-gated VIX-reversal picks stay profitable 2020-26 (+$342..+$566). On paper as bot V.
- Trading the VIX CFD itself: no 1-minute VIX history, not testable to our standard.
- VIX combos (Nov 30 evening): 2-signal dip only when prior-day VIX < its 70th percentile passes on US500 (7 of 12 settings);
  walk-forward: all picks profitable 2020-26 but drops often > $300 (like D). Paper bot E (quick TP 0.3, 2012-23 +$877 drop $167,
  2024+ +$288 drop $62). USTEC VIX-reversal walk-forward: every top pick profitable 2020-26 (+$242..+$751). Confirms V.

## FX crosses + oil (remote/fx_more_oil/): 8 small passers on USDCHF, GBPJPY, EURGBP, EURAUD, GBPAUD -> paper F5-F12 (shadow).
UKOIL data passes with a Wednesday 10:30 EIA anchor but no bot passes. EURCHF and WTI data fail the audit.

## US stocks (remote/stocks_daily/, daily-bar worst-case engine, Yahoo vs Nasdaq audit passed for 15 tickers)
Paper rules pass on MSFT Q, META Q, NVDA T. Grid + walk-forward survivors only on NVDA and MSFT. On paper (shadow, 1 share):
S1 MSFT Q, S2 META Q, S3 NVDA T, S4 MSFT IBS, S5 NVDA 2-signal dip. ~$20-150/yr each.

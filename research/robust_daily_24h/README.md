# Robust daily quick-win search (Dec 1-2 2026, 24-hour run)

## Data and checks
- Yahoo daily cash indices: ^GSPC ^NDX ^DJI ^RUT ^GDAXI (from 1985), and ^FTSE ^N225 ^FCHI ^AXJO ^HSI ^STOXX50E (fetch_more.py),
  stamped with exchange-local dates.
- 2nd source: daily returns vs country ETFs (EWU/EWJ/EWQ/EWA/EWH/FEZ, SPY/QQQ/DIA/IWM) correlate best at lag 0, so there is no date shift.
- Only High/Low/Close are used, because cash opens are stale before ~2000. Start dates are set where real H/L exist (AXJO 2005, HSI 2004).
- Minute check: US500/USTEC histdata 1-min (DST-fixed loader, incl. the 2019+ US/EU mismatch-week fix).
  - The 9:30 NY open spike sits at the expected UTC minute (wdst-style check in the session log):
    - SPX: winter 13/15, summer 14/15, March mismatch 14/15, Nov mismatch 15/15.
    - NDX: 15/15, 14/15, 15/15, 15/15.

## Method
- 63 long-only dip signals (IBS, RSI2-4, %R2-10, N down closes, N-day lows, Bollinger, below 5-day average, weekday down,
  big down day, 2-day drop, 2-day IBS, ConnorsRSI-like), each only above the 200-day average.
- Grid: x calm filter x TP 0.15-0.8 ATR x stop none/1.5/3 ATR x exit (close above prior high / 5 days / none) x entry (close / next day).
- One order, US500 0.14 lot, Exness cost 0.40+0.10 pt, today's price level.
- Daily bars replayed through the same basket engine with 3 intraday path orders.
- 8,784 versions; 976 with no stop and no exit were dropped because their drawdown can't be measured.
- Design: US500 2012-2023 only. Profit >0 in every path, closed drop <= $300, win >= 80%, >= 100 trades.
  - 1,270 passed.
- Frozen tests:
  - US500 1990-2011: profit >0 and drop <= $300.
  - US500 2024-26: profit >0.
  - 921 passed both.
- Random-day placebo of those 921 (same count, same uptrend filter, same exits):
  - Only 14.7% pass the US500 chain.
  - Real beats random in 1990-2011 94.6% of the time and in 2024+ 92.4%.
- 10 other indices (same $ notional, cost scaled):
  - 13.4% of real passers are profitable with drop <= $300 on >= 8 of 10 indices, against 0.4% of random-day versions.
  - None pass all 10. Russell fails nearly everything in 1990-2011.

## Pick (chosen by US500 2012-23 rank among those passing everything, not by portfolio result)
**%R10 dip**
- Entry: index above its 200-day average and the close in the bottom 20% of the 10-day high-low range. Buy 1 order at the close.
- Exits: target +0.8 ATR14, stop -3 ATR14, or sell at the close of the first day that closes above the prior day's high.

US500 (daily replay):
| Period | Profit | Win | Drop |
|---|---|---|---|
| 1990-2011 | +$32/yr | 81% | $81 |
| 2012-23 | +$35/yr | 83% | $94 |
| 2024-26 | +$72/yr | 88% | $70 |

- Minute engine, US500 2012-23: +$26/yr, win 80%, drop $88. 2024+: +$95/yr, win 90%.
- Minute engine, USTEC (0.05 lot) 2012-23: +$58/yr. 2024+: +$65/yr.

10 Exness-tradable indices at ~$1,000 notional each (US500, USTEC, US30, GER40, UK100, JP225, FR40, AUS200, HK50, STOXX50), assumed Exness spreads:
| Period | Profit | Win | Worst drop |
|---|---|---|---|
| 1990-2011 | +$153/yr | 76% | $535 |
| 2012-23 | +$246/yr | 78% | $443 |
| 2024-26 | +$351/yr | 75% | $501 |

- 12 losing years of 37. 2008 -$105, 2022 -$77.
- With costs doubled: $140 / $218 / $307 per year, drop $584.
- Random entry days (20 seeds) earn a median $67 / $80 / $147 per year; real beats random 100%.
- Smaller targets raise the win rate (TP 0.3: 86%, TP 0.3 with no prior-high exit: 91%) but drops grow to $700-850 in 1990-2011.

## Caveats
- Win rate ~75-80%, not 90%.
- Profits are small per index.
- Exness min lots and contract sizes for the non-US indices are NOT verified. Check them in MT5 before any real use; notional per trade must stay ~$1,000.
- Paper: robust_dip_paper.py (tradingagents-lab/robust_dip_paper), SHADOW, from Dec 2 2026.

## Dec 1 later: checks that CHANGE the verdict
**Minute-data check on 6 more indices**
- Data: histdata 1-min CFD data for GER40, UK100, JP225, FR40, AUS200, HK50, 2012-2026, DST-fixed loader.
- Anchors: the local open spike sits at the expected minute (UK 13-15/15, FR 12-14/15, HK 11-14/15, JP 10-11/15, GER 7-9/12).
  - AUS200 has no spike, because the ASX open is staggered and the CFD trades overnight.
- Daily closes from the minute data match the Yahoo cash closes at lag 0 (corr 0.80 GER with its gap, 0.96-0.99 others).

Same %R10 rule in the minute engine at ~$1,000 per trade:

| Index | 2012-23 | 2024+ |
|---|---|---|
| US500 | +$24/yr (win 80%) | +$90/yr (90%) |
| USTEC | +$42/yr | +$46/yr |
| FR40 | +$43/yr | +$38/yr |
| GER40 | $0/yr | -$6/yr |
| UK100 | -$5/yr | +$31/yr |
| JP225 | -$3/yr | +$66/yr |
| AUS200 | +$4/yr | -$14/yr |
| HK50 | +$10/yr | -$2/yr |
| 8 together | +$116/yr, drop $431 | +$248/yr, drop $382 |

- Deciding after the European closing auction does not change this (GER +$5, UK -$4, FR +$37).
- Conclusion: the daily cash-index replay overstates the non-US indices. Only the US indices (and maybe FR40) pass when traded on CFD prices.
- Paper: non-US bots stay as "Shadow (weak in minute test)" for tracking only.

**Cross-market design check**
- Re-running the whole 8,784-version search designed on DAX instead of US500: 656 versions pass the design gates on both.
- The 2012-23 profit ranks correlate 0.53 across all versions.
- %R10 dip ranks in the top 1.2% on DAX too.
- DAX's own winners (Thursday-down buys) do NOT work on US500.

**Filters on the 10-index set (designed on 2012-23)**
- Global breadth (7+ or 5+ of 10 above 200-day), "not all up", VIX < 25, VIX >= 15: none improves profit per drop. Not used.

**Other markets with the frozen rule**
- 70 US stocks: 90% positive in 1990-2011, but only 66% in 2012-23 and 57% in 2024+, against random 59%. No edge now.
- Gold, 7 FX pairs (minute engine): ~0.
- 27 crypto coins (Binance daily): 56% / 48% positive, real beats random 52%. No edge.

**Other families**
- Month-end (turn of month): positive on most indices before 2024 but fading since. All indices trade the same days (plan drop $820-1,320). Not added.
- Shorting rallies below the 200-day average: loses.

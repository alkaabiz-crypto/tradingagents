# Sell before big news: test and news filter on the 6-bot plan (Nov 30 2026, tradingagents)

## Events
- FOMC: 119 scheduled decisions 2012-2026, 14:00 New York (12:30 in 2012). The two emergency moves in 2020 are excluded.
- Jobs report (NFP): 160 releases at 08:30. CPI: 140 releases at 08:30.
  - Dates come from the EURUSD 1-min 08:30 spike, one per month.
  - The real dates are public in advance; the spike only recovers them.
- Jackson Hole: 12 Chair speeches, 10:00 (too few to trust).
- Not tested: ECB/BoE/BoJ decisions and big-tech earnings. No reliable date lists can be reached from the cloud.

## Data
- Corrected histdata 1-min (research/dca-signal-bots/code/hdload.py) for US500, USTEC, gold, EURUSD, GBPUSD, USDJPY and UKOIL.
- Every market lines up with Yahoo futures/FX 5-min at a 0-minute lag. This includes the Oct 26-30 2026 week, when US and EU clocks differ.
- BTC uses Binance 15-min bars from 2017.

## Method and pass bars
- Grid:
  - Entry: 1h, 2h, 4h, 1d, 2d or 3d before the event.
  - Exit: 5 min before, 15 min after, 1 h after, or the next day.
  - Direction: SELL and BUY.
  - Exness spread plus slippage, minimum lots, today's prices.
- Placebo: the same weekday and time 1-10 weeks away, 300 draws. Benjamini-Hochberg correction at q 0.10.
- Pass bars:
  - At least 30 events.
  - Positive in 2012-19, in 2020-26, pre-2024 and 2024+.
  - t >= 2, at least 55% wins, still positive at 2x costs, worst drop no more than $300.

## Results
- **SELL before events does not work.**
  - Of 434 sell set-ups with at least 30 events, only 8 are positive in all four periods, and none passes all the bars.
  - The median sell result is negative for all three event types: CPI -$148, FOMC -$78, NFP -$38.
  - The best sell, GBPUSD from 2 days before the jobs report to 1 hour after, has only 52% wins and +$14 since 2024.
- **The opposite works: BUY USTEC before the Fed (the known "pre-FOMC drift").**
  - Buy at 15:55 NY two days before the decision; sell 1 hour after it.
  - 115 trades, $52/yr at 0.05 lot, 63% wins, t 3.57, placebo p < 0.003, worst drop -$69, still positive at 2x costs.
  - Positive in every period, but thin since 2024 (+$54).
  - Neighbouring set-ups hold: entry 1 day before t 3.28; US500 t 3.51.
  - On paper from Dec 2026 in tradingagents-lab/event_paper/ (next trade: buy Mon Dec 7 15:55 NY, sell Wed Dec 9 15:00 NY).
- Small FX passers (buying EUR/GBP vs USD before CPI) make $8-17/yr. Too small to bother with.
- BTC: no passer. The FOMC buy fails 2012-19.

## News filter on the 6-bot plan (U+I+T+W+D+V), filt.py, 20 placebo date shifts each
| Variant | 2012-26 profit | Worst drop | Profit / drop |
|---|---|---|---|
| none | $10,755 | -$518 | 20.8 |
| skip new baskets 24h before | $10,046 | -$488 | 20.6 |
| skip 48h before | $9,051 | -$444 | 20.4 |
| close 5 min before | $8,576 | -$514 | 16.7 |
| skip 24h + close | $8,430 | -$467 | 18.0 |
| skip 48h + close | $7,729 | -$479 | 16.1 |

- Every filter loses more profit than it saves in drawdown, so the plan's risk-adjusted return gets worse.
- The skip filters cut the drop more than the placebo dates do, but only because they skip trades, and buying before the Fed is itself profitable.
- Verdict: NO filter. DCA6_EA stays as it is.

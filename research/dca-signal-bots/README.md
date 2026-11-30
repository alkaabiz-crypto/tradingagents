# Signal-led DCA bots (tradingagents skills only), tested 2026-11-29

> **WARNING (Nov 29 2026 21:00 UTC): results below are from before the DST and price-level fixes and are wrong. See CORRECTED.md.**

Question (Hazza): keep trying plain DCA baskets (first order, extra orders as price moves against, one basket take-profit),
but let the tradingagents skills decide when and which way to start a basket and when to stop adding.
Nothing from day-trader-skill is used.

## Setup
- Signals (daily, computed at the bar close, no look-ahead), all from this repo: lab dip/rip rules (IBS, 10-day low/high,
  Williams %R(2), RSI(2), Connors R3), candle brain (tradingagents/analytics/candles.py: reversal patterns at 10-day
  lows/highs, with/without 200-day trend, and a walk-forward "brain" that only trusts patterns with |t| >= 1.5 on past data),
  market-analyst indicators (RSI14, Bollinger, MACD + 50-day, 50/200 SMA trend, 10-EMA pullback), NR4 breakouts.
- DCA engine (code/eng.py, eng2.py): 1-minute bid bars, basket opens at the signal, extra orders every step x ATR(14)
  (or fixed points), lots x1/1.5/2, TP from the basket average, optional basket stop, signal-off exit, 5-day cap,
  "only add while the 200-day trend agrees". Same-bar conflicts resolved against us.
- Markets and Exness Standard swap-free costs at min lots: US500 0.14 (0.40 spread), USTEC 0.05 (1.12), gold 0.01 (0.20),
  EURUSD 0.01 (1.2 pip), UKOIL 0.01 (0.04), BTC 0.01 ($6.40), plus slippage. Histdata 1-min 2012-Nov 2026, Binance BTC 2019-Oct 2026.
- Rules: tune on 2012-2023 (profit, worst drop <= $300 incl. floating, >= 60% baskets won), then check 2024+, coin-flip
  direction and random-day baselines (8 seeds each, must beat mean + 2 sd in BOTH periods), 1-week windows with random
  start hours (no week may drop > $300), spread x1.5, and at least half of one-step neighbours passing.

## Result
78,400 settings (14 signals x 800 x 6 markets + extra dip-family runs). Gold, EURUSD, UKOIL, BTC: 0 pass (none beat the
coin flip in both periods). US500/USTEC: the close-of-day dip/rip fade family carries over from 2012-23 to 2024+.
3 settings pass every check:

1. USTEC IBS DCA (picked, + trailing TP from the add-on retest)
   IBS < 0.2 and NDX above 200-day -> BUY basket at 15:56 NY; IBS > 0.8 and below 200-day -> SELL basket.
   0.05 lot, up to 3 extra 0.05 orders every 0.15 x ATR14 (adds only while the 200-day trend agrees), TP 0.2 ATR from the
   average with a 0.03 ATR trailing TP, basket stop 3 ATR, close at the next close if it is beyond the prior day's high/low.
   2012-23: +$1,042, worst drop $157, 450 baskets, 95% won (coin flip +$546+-145, random days -$83).
   2024-Nov 2026: +$934, worst drop $131, 121 baskets, 98% won (coin +$493+-87, random days +$136).
   Per year: 2012-16 slightly negative (-$17 to -$34), 2020-22 +$150-520, 2024 +$227, 2025 +$282, 2026 +$424.
   ~40 baskets a year, median hold 11 h. Random 1-year starts on $1000: 73% green, worst -$109, max drop $157.
2. USTEC IBS DCA variant (step 0.25, x1.5 step, 2 extras, lots x1.5): close copy of 1.
3. US500 %R(2) DCA: %R(2) < -90 above 200-day -> BUY, > -10 below -> SELL, 0.14 / 0.28 / 0.56 lots every 0.25 ATR,
   TP 0.3 ATR, no stop, signal-off exit. 2012-23 +$849 / drop $246; 2024+ +$559 / drop $139; 95-97% won;
   random 1-year starts 85% green, worst -$149.
Both bots together: 2024 +$402, 2025 +$502, 2026 +$588; worst combined drop $311 (Feb 2020), $209 since 2024. Daily corr 0.32.

## Add-on retest (Hazza, Nov 29): 7,200 combinations per bot
More extra orders (4/5/6/8), fixed spacing (USTEC 30/60/100/150 pts, US500 8/15/25/40), trailing stop loss (1/1.5/2.5 ATR),
trailing TP (0.03/0.05/0.1 ATR), news (FOMC/NFP/CPI pause 30 min before to 60 after, or exit 5 min before), entry filter
(RSI14 vs 50, above/below 50-day, Bollinger mid, MACD turning, calm volatility).
- Trailing TP 0.03 ATR: small gain in both periods, same drop -> kept for USTEC (the coin flip gains about as much, so it is
  mechanics, not extra edge).
- More extra orders: more profit but the drop grows as fast or faster (US500 x2 lots with 6-8 orders = up to 36 lots); rejected.
- Fixed 60-pt spacing: worse than ATR spacing before 2024. Trailing stop loss: cuts profit 30-90%. News pause: no effect;
  news exit: -$100 to -$250. Extra indicator filters: fewer baskets, lower profit; none improve profit per $ of drop.
Selecting combinations on both periods would be curve-fitting; only changes that also win when picked on 2012-23 alone were kept.

## Paper
/mnt/project-files/tradingagents-lab/dca_paper/dca_paper.py (copy in code/): replays Yahoo 1-min NQ=F / ES=F bars from
2026-11-30 through the same engine; combined kill -$300.

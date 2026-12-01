# Big-target trades (volume profile, order flow, ICT) pushed toward 90% wins - Dec 1, 2026 (tradingagents)

Ask (Hazza, Nov 30): test the reel trades (ES futures, volume profile + order flow, stop ~47 ticks / target ~72 ticks, R:R 1.5)
and the ICT / smart-money reel (NY kill zone, premium/discount, order blocks, FVG, OTE 0.62-0.79, liquidity sweeps), and push
them to >90% wins with news, IBS, VIX or anything else. 12-hour run.

## Data and time checks (passed)
- histdata 1-min 2012-Nov 2026 (US500, USTEC, gold, UKOIL, EURUSD, GBPUSD, USDJPY, GBPJPY), loaded with the DST-fixed loader
  (hdload.stamps_to_utc). anchor.log: NY 9:30 open spike present every year, summer, winter AND US/EU mismatch weeks (0 bad groups).
- xcheck.log: 5-min returns vs Yahoo ES=F / NQ=F / GC=F line up at lag 0 (corr 0.97-0.99), incl. the Oct 26-30 2026 mismatch week.
- BTC: Binance 1-min 2018-Nov 2026 (UTC epoch). NY 9:30 spike present in summer, winter and mismatch weeks.
- Real volume: histdata has no volume, so profiles are time-at-price (TPO). volcheck.py: ES futures hourly volume profile (Yahoo,
  2 years) gives the same "value building higher/lower" label on 86% of days, and the same no-edge result.
- Costs: Exness Standard swap-free spread + slippage (US500 0.4+0.1, USTEC 1.12+0.3 (x1.5 for ICT at the open), gold 0.20+0.05,
  BTC 6.40+2). Min lots. Prices scaled to today's level.
- A same-bar look-ahead in limit/stop-entry setups was found and fixed mid-run (biased/ results discarded).

## Results
| Test | Variants | Best win rate holding in all 4 periods (pre-2024, 2024+, 2012-19, 2020-26) |
|---|---|---|
| Reel setup as is (US500 11.75 pt stop / 18 pt target) | 40 setups | 42-46% (break-even ~40%), no edge |
| Profile setups + 2 stacked filters (IBS, VIX, news days, trend, open vs value, order-flow proxies), intraday, 8 mkts | 2.1 million | ~75% at R=1 on ~55 trades; none survives the multiple-testing check (rank.log) |
| Same with R=1.5 / 2 | | ~70% at best |
| Multi-day brackets (hold 1-10 days), 9 mkts incl. BTC | 400k | ~80% (US500 short after a failed value-high day, n=58) |
| News-timed brackets (CPI, NFP, FOMC: continue or fade) | 2,304 | ~65% (US500 fade first 5-min FOMC move) |
| ICT intraday (1m/5m/15m, London/NY kill zones, sweep of overnight or prior-day high/low, FVG, OB, OTE 0.62/0.705/0.79) | 14,400 incl. BTC | typical 37-38%; best 68% (USTEC 15m OB long after overnight-low sweep, target SMALLER than stop) |
| ICT daily (turtle-soup sweeps, daily FVG + OTE) | 3,000+ | ~50%; best 67-74% on 23-40 trades |
| Machine learning (LightGBM, walk-forward: trained only on earlier years) on all profile/news/IBS/VIX/order-flow features | 9 mkts x 4 brackets | no lift, except gold 0.3 ATR 1R top 5%: 68% vs 56% base, fading to 62% in 2024-26 |

No trade reached 90% at R >= 1. Mathematically a 90% win rate at 1.5R would need an edge far beyond anything found in any
liquid market here; with random entries the win rate at 1.5R is ~40%.

## Correction (Dec 1, later): multi-day bug
The first multi-day runs (multiday.py, valm.py, ictd.py) compared prices across days that were each scaled to today's level
separately, so every day's close looked identical. Fixed (core returns scl; simm/simx rescale each later day into the entry
day's scale). The "US500 failed value-high short" (83%) was an artifact: corrected it wins 36% and loses. Its shadow bot was removed.
After the fix: multi-day brackets best ~73% in all 4 periods on 58-69 trades (e.g. US500 LONG the day after a failed value-high
day, i.e. a plain next-day bounce); ~68% on 150+ trades. ICT daily best ~60%.

## New families (coordinator follow-up)
- Cross-market leads (leadlag.py), 5-min data, US500/USTEC/gold/oil/FX/BTC, next 5-30 min: correlations <= 0.015, hit rate after
  the biggest 1% of moves 47-52%. Nothing tradable after costs.
- Bigger-target exits on the proven dip signals (dipbr.py / dipval.py), US500 + USTEC: ~60-64% wins at R 1-1.5 with 1.5-2 ATR
  stops; e.g. US500 IBS<0.1, stop 2 ATR, 1R, 3 days: 64% wins, 337 trades, placebo random days 57% (p=0.007), +$1,654 at 0.14 lot,
  drop -$209. Same signals as the I/T DCA bots already on paper, so nothing new added.
- 40 large US stocks (stocks_br.py), discover on 20 / validate on 20 unseen + pre/post 2024: dip entries with brackets 54-57% at 1R.
- Seasonality (month-end, weekday, pre-FOMC) and VIX regimes were part of the filter sets above: best ~68-73%.

## Leads
None passes. The old lead 1 is withdrawn (bug, see above).
2. USTEC 15m ICT order-block long after overnight-low sweep: 68% (placebo 60%), +$188 in 15 years at 0.05 lot, 4 losing years,
   R 0.76. Not on paper.
3. US500 FOMC 5-min fade: 65% on 110, not significant. Not on paper.

BTC (Binance 1-min 2018-26) added: profile+filters best ~71-76% on small samples; ICT best ~55%; multi-day ~61%; machine learning no
robust lift (2024-26 below base). Same conclusion.

# Audit of all tradingagents backtests and paper code (Nov 29 2026, night)

tradingagents only. day-trader-skill has its own audit file. The DST fix was already done by the DCA thread and is not repeated here.

## Data check (mandatory rule): PASSED
histdata 1-min data was downloaded fresh and loaded as New York local time with DST (SPXUSD, NSXUSD, XAUUSD, 2012 to 13 Nov 2026).
- The 9:30 NY open spike lands at 9:30-9:31 NY in both January and July (x2.8-4.4 vs the prior 30 min).
- The 17:00-17:59 NY break is empty in both January and July (3-7% of the normal bar count).
- The 16:00 close vs Yahoo ^GSPC/^NDX gives a daily return correlation of 0.997 in winter and in summer. Shifting by one day does not improve it (-0.11), and the median level gap is 3-4 bp.
- Binance BTC daily close vs Yahoo BTC-USD gives a return correlation of 0.996, with no day shift.

## Mistakes found and fixed
1. **The crypto price source made every crypto breakout look better than it is (biggest finding).** Yahoo BTC-USD, ETH-USD and alt-coin bars are an averaged multi-exchange price. Their daily ranges are 7% narrower than a real exchange and the wicks are smoothed. Breakout rules buy and sell on those wicks. On Binance (a real exchange), the same rules make much less money:
   - BTC Williams k0.5, 0.01 lot: since 2024, $271/yr (Yahoo) vs $121/yr (Binance), with a $288 drop. 2025 goes from +$94 to -$154.
   - BTC NR4, 0.01 lot: $196/yr vs $170/yr, with a $129 drop. It holds up.
   - ETH Williams, 0.1 ETH: $97/yr vs $24/yr. ETH NR4: $78/yr vs $47/yr.
   - Alt-coin breakouts from the brains / final-9 list fail on Binance. Since 2024: XRP Williams -$125/yr, ADA NR4 -$14/yr, ADA Williams -$325/yr, XLM Williams -$324/yr, DOGE Williams -$134/yr (t below 0). Since 2018, only ETH NR4/NR7/Williams and XRP NR4 keep t > 1.
   - **Plan A at 1x minimum lots, Jan 2024-Oct 2026:** $691/yr with a $363 drop on Yahoo, vs **$515/yr with a $378 drop on Binance**. Since 2019 it is $291/yr with a $404 drop, and 2022 was -$41. At the paper size (2x lots) the worst drop would be about $756, past the -$680 (2,500 AED) kill line.
   - Fix: new cryptofeed.py. Every paper script (planA_paper, nr4_paper, daily3_paper, swing_paper, brains_paper, signals_today, intraday_paper, crash_skip_paper) now gets crypto bars from Binance spot klines (data-api.binance.vision), with Yahoo as a fallback. Index data is unchanged.
2. **Futures roll in the DCA paper bot.** dca_paper.py replayed Yahoo ES=F/NQ=F continuous futures. The mid-December 2026 roll jumps about 40-60 US500 points, which would fake a take-profit or a loss. Fix: to_cash() scales the bars to ^GSPC/^NDX with one ratio per session day.
3. **Price level in the DCA backtest.** The engine counted 2012-23 points at that year's price (SPX 1,300-4,700), so old drops look 2-4x smaller than they would be today. US500 %R2 DCA scaled to today's price: 2012-23 is $113/yr with a **$603 drop** (it was reported as $246), and 2024+ is $206/yr with a $117 drop. It FAILS the $300 drop rule. The DCA thread confirmed this and removed it from paper.
4. **Plan A paper: the live-bar filter never worked.** It compared midnight stamps with 21:00, so a run during US hours would count today's unfinished SPY bar. It now drops today's bar before 16:10 NY. A day where both BTC sides fill is now charged two spreads, not one.
5. **Plan A EA (v1.01):** it now refuses to trade if BTC or ETH daily history has not loaded. Before, missing ETH bars made the 50-day average too low and forced a buy. The trading rules are unchanged.

## Checked and fine
- Plan A EA vs the backtest: the US500 leg at 15:55 NY earns the same as at the 16:00 close (2012-23 $52 vs $46/yr, 2024+ $141 vs $138/yr at 0.28 lot). DST handling, NR4 ties, the OCO stop and the 3-day hold all match the rules.
- Using ^GSPC instead of SPY (dividend drops) for the US500 10-day low changes little: 2024+ $95 vs $98/yr at 0.14 lot.
- The dashboard cards match the ledgers (Plan A, BTC NR4 -$16.32 both-sides day, USTEC IBS).
- The yearly math divides by the real number of years: 2024 to Nov 2026 = 2.87-2.9.
- Gold GC=F roll bias in the gold AI paper is small: GC=F vs GLD drifted 0.6% over 18 months.
- USTEC overnight on 1-min NSX (16:00 to 9:30), 0.05 lot: 2024+ $78-96/yr with a $174-240 drop. That is a little weaker than reported, with no bug. It is off anyway while NDX is below its 200-day.

## Still open (needs Hazza's PC)
- Exness's own BTC/ETH D1 bars and spreads at 00:00 UTC have not been checked. They decide which feed (Yahoo or Binance) the Exness price is closer to. Export them from MT5 when the PC is on.

## Independent re-check of the 4 US500 DCA bots (Nov 29 2026, 23:00 UTC)
This uses my own engine (research/audit_recheck/), my own data load and daily bars, today's-price sizing, Exness 0.40 spread plus 0.10 slippage per fill, and adverse same-bar fills (stop or add before TP, no TP in a bar that added). The data check passed.
| Bot | 2012-23 $/yr, worst drop | 2024+ $/yr, worst drop | Claimed |
|---|---|---|---|
| A %R2-80 calm | +$164, $266 | +$368, $84 (2024 +320, 2025 +419, 2026 +316; only 2017 -34) | drop $266/$84, 2024 +320, 2025 +418, 2026 +305: REPRODUCED |
| B %R2-80 calm 5-day | +$107, $169 | +$176, $58 | $169/$58, 152/214/132: REPRODUCED |
| IBS long | +$125, $258 | +$230, $194 | drop $258, 194/274/181: REPRODUCED, but 2023 was -$129, so "every year green" is wrong |
| IBS<0.1 all-day | +$93, $245 | +$304, $97 | drop $245, 2025 +415: REPRODUCED (2024 +140, 2026 +245) |
With 3x costs and entering 2 minutes late, each bot stays positive and the drops move by at most about $35.
All 4 together on one $1,000 account: 2012-23 worst drop between $440 (closed baskets) and $800 (every open basket at its worst), which FAILS $300. 2024+ is +$1,080/yr with a $134-289 drop. IBS pair alone pre-2024: $253-531. A+B alone: $252-496. So run one bot per $1,000, not all on one account.

## Re-check of the newest claims (Nov 29 2026, 23:45 UTC). Same independent engine, today's prices; the data check passed.
- **US500 5-day-low DCA** (0.14 + 0.21 at 0.25 ATR, TP 0.3 ATR, 5-day cap): 2012-23 +$963 ($80/yr), drop $157; 2024+ +$344 ($120/yr), drop $114. REPRODUCED exactly. Not stated in the claim: 2012 lost $69 and 2023 lost $10.
- **USTEC %R5-90 calm** alone: 2012-23 $91/yr, drop $210; 2024+ $195/yr, drop $124. 2014 lost $37.
- **$1,000 pair, USTEC %R5-90 calm + US500 IBS<0.1 all-day:** no losing year 2012-2026 (REPRODUCED). 2024 +350, 2025 +574, 2026 +434 to 13 Nov (claimed 405/589/471). 2012-26 $245/yr; since 2024 $499/yr. Worst drop $182 (closed baskets) to $392 (both bots at their worst on the same day). The claimed $251 sits in that range, but the extreme case breaks $300.
- **10,000 AED four-bot set (A + USTEC %R5 + IBS long + IBS<0.1):** no losing year (REPRODUCED). 2024 +864, 2025 +1,267, 2026 +931 (claimed 919/1,282/968). 2012-26 $593/yr, since 2024 $1,098/yr. Worst drop $393-734; the claimed $524 sits in that range. $734 is 27% of 10,000 AED.

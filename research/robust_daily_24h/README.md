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

## Dec 1: all 921 US500 passers re-tested on minute CFD data, 8 indices (wmin_grid.py)
| Index | Real versions positive 2012-23 / 2024+ | Random-day versions |
|---|---|---|
| US500 | 95% / 100% | 63% / 84% |
| USTEC | 98% / 92% | 77% / 64% |
| JP225 | 74% / 78% | 55% / 71% |
| FR40 | 79% / 51% | 66% / 42% |
| HK50 | 65% / 82% | 31% / 64% |
| GER40 | 58% / 75% | 55% / 83% |
| UK100 | 38% / 89% | 46% / 82% |
| AUS200 | 64% / 37% | 57% / 44% |

- 46 real versions pass (profit >0 both eras, drop <= $300) on 7+ of 8 indices. No random version passes on more than 6.
- **Second pass, "3-down" (best 2012-23 total among those 46)**:
  - Rule: 3 down closes in a row, index above its 200-day average. Buy 1 order at the close. Target +0.8 ATR14, stop -3 ATR14, no other exit.
  - Minute CFD, 8 indices at ~$1,000 each:
    - 2012-23: +$151/yr, win 84%, drop $288.
    - 2024+: +$404/yr, win 88%, drop $167.
  - Losing years: 2018 -$168, 2020 -$56, 2022 -$56.
  - Random entry days (10 seeds): -$28 to +$85/yr, against real $151.
  - Daily replay 1990-2011 (unseen): positive on 7/8 (US500 +$29, USTEC +$64, GER +$25, UK +$18, JP +$7, FR +$33, HK +$8, AUS -$0), drops <= $217.
  - US500 alone is weak in 2012-23 (+$1/yr minute). The strength is the spread across 8 markets.
- Paper: robust_dip_paper.py writes ledger_down3.json and board rows "RD 3-down ..." (SHADOW).

## Dec 1: full grid on minute CFD data, 8 indices, designed on 2012-2019 only (wmin_full.py, wmin_full_table.csv)
- 7,808 versions.
- Design gate: positive on 7+/8 indices, each drop <= $300, average win >= 80%, 400+ trades. 332 pass.
- Out of sample: 83% of them are positive in 2020-23 and 99% in 2024+. Base rate over all versions is 74% and 95%.
  - Dip-buying above the 200-day average is broadly positive in indices; the design adds a modest lift.
- Rank correlation of 2012-19 profit with 2020-23 profit is 0.38, and with 2024+ 0.46.
- 3-down (TP 0.8) ranks #10 of 332 on design.

## Adds and quick targets on 3-down (wmin_add.py; 8 indices, minute CFD)
| Version | 2012-19 | 2020-23 | 2024+ |
|---|---|---|---|
| TP 0.8, no adds | +$165/yr, 85%, dd $288 | +$123, 83%, dd $198 | +$404, 88%, dd $167 |
| **TP 0.3, no adds ("quick")** | +$68, 93%, dd $312 | +$96, 94%, dd $84 | +$164, 94%, dd $130 |
| TP 0.5 + 1 add at 1 ATR | +$118, 93%, dd $566 | | |
| 2 adds | dd $1,514 (fails) | | |

- Quick version, 1990-2011 (daily, unseen): +$60/yr, win 92%, dd $350 across 8 indices.
- Random days with the same exits also win ~90% (small target, wide stop), but earn less. Real beats random 10/10 (2012-19), 9/10 (2020-23), 8/10 (2024+).
- Paper: ledger_down3_quick.json, rows "RD 3-down quick ...".
- Adds again raise the drop sharply. Not used.
- Cost check for 3-down quick (8 indices, minute engine):
  | Costs | 2012-19 | 2020-23 | 2024+ |
  |---|---|---|---|
  | x2 | +$34/yr | +$83 | +$147 |
  | x3 | +$12 | +$64 | +$135 |
  - The small target makes it cost-sensitive. Check live Exness spreads at each index's close before real use.

## Dec 1 night: neighbour check of 3-down (wmin_trend.py; 8 indices, minute CFD; eras 2012-19 / 2020-23 / 2024+)
- Varied the number of down days (2/3/4), the trend filter (none/50/100/200-day) and the target (0.3/0.8 ATR).
- 3-down + 200-day, as used on paper, sits on the best profit-per-drop frontier:
  - TP 0.8: +$165 / +$123 / +$404 per year, drops $288 / $198 / $167.
  - TP 0.3: +$68 / +$96 / +$164, drops $312 / $84 / $130.
- With no trend filter it earns more but drops grow to $490-520 (TP 0.8).
- 2-down loses in 2020-23 (TP 0.8) or has drops up to $1,270 with no filter.
- 4-down is mostly positive but small.
- 50- and 100-day filters are no better than the 200-day.
- Verdict: the neighbourhood is mostly positive, so the pass is not a single lucky setting. Keep the paper versions unchanged.
- Paper check: robust_dip_paper ran in the 22:22 UTC paper job on Dec 1. All three ledgers start Dec 2 with no errors.

## Run 2, Dec 2-3 (second 24 hours)

All tests use the minute CFD engine (histdata 1-min, DST-checked as above) for 2012-2026 and
daily bars for 1990-2011. Gates unchanged.

| Family | Result |
|---|---|
| Intraday dip grid, 8 indices, 576 versions (intra.py) | FAIL: 0 versions positive in 2012-19 |
| Union 3down OR rsi4 OR wr10, TP 0.3 ATR (wmin_union.py) | Minute 2012-26 good ($115-291/yr, 93% win, beats random) but 1990-2011 daily drop $761: FAIL |
| Overnight close-to-open holds (overnight.py) | FAIL: 53-62% win |
| FX + gold full minute grid (wmin_fx.py) | FAIL: 286 design passers, out-of-sample share positive 63%/86% vs base rate 62%/79% (no skill) |
| Concurrency cap on 3-down quick / union (wcap.py) | No improvement: cap trades profit for drop; union still drops $517+ in 1990-2011; 3-down cap 2 halves 2012-19 profit |
| Weekly-bar dips, 11 signals x 3 TPs (wweek.py, wweek_old.py) | FAIL: best (weekly %R4>90, weekly 8-week low) small and beat random 2012-26, but 1990-2011 frozen check equals random (-$7 to +$19/yr, random +$3 to +$16) |
| Frozen check of 3-down rules on 34 unseen US-listed ETFs (sector, country, size; wetf.py; 0.03% cost) | SUPPORTS existing shadow rules (not a new pass): 3-down quick TP 0.3 positive on 29/34 in 1999-2011, 22/34 in 2012-23, 29/34 in 2024+, median win 89-92%, beats random days on 29/34. TP 0.8: 29/22/27 of 34, beats random 27/34. ETFs are not on Exness. |
| Max-hold time exit (2/3/5/10 days) on 3-down quick (wtime.py) | FAIL: lowers win rate and raises 1990-2011 drop ($350 -> $388-575); 10-day same as none |
| Pre-holiday long US500/USTEC (wholi.py) | FAIL: 1990-2011 negative and no better than random days |
| Frozen 3-down quick on 70 US stocks (wstk3.py, 0.05% cost) | SUPPORTS the 3-down effect (not a new bot): TP 0.3 beats random days on 48/67, 45/70, 40/70 stocks (1990-2011, 2012-23, 2024+), ~2x random profit since 2012, win ~91%. But only ~$18/yr per stock, today's big survivors (bias), same-day trades across stocks are one bet, Shariah screening needed. TP 0.8 does not beat random in 2012-23. |
| Equal-risk sizing across the 8 indices for 3-down quick (wrisk.py) | No real change (+$76/$100/$175 per yr vs +$68/$96/$164, drops same). Keep equal $ size. |
| Cross-market divergence dip on 6 non-US indices: local down day(s) after a US up day (wlead.py, wlead2.py) | FAIL: 2-down + US up beats random but is no better than plain 2-down (which the 8,784 grid already covered); the US condition adds nothing |
| Entry-delay check for 3-down quick (wdelay.py) | Holds with a 5-15 min late entry (+$52-85 / $80-95 / $103-153 per yr); fades with 30-60 min delay. Orders must go in near the cash close. |
| Calendar dips: options-expiry week, non-expiry weeks, Monday down after a down Friday (wcal.py, wcal2.py) | FAIL as a new rule. Opex/non-opex lose in 2012-19 or 2020-23. Monday 2-down looked good (TP 0.3: \$67/36/53/71 per yr, dd <= \$193, beats random) but a third of its days are 3-down days; without them it makes only \$3-28/yr (random level), and per-index results are mixed. Adds nothing beyond 3-down quick already on shadow paper. |
| Next-open entry for 3-down quick | Not run separately: the delay check already shows the edge fades with 30-60 min late entry, so a next-open entry would not hold it. |
| Gap-down open reversal on 8 indices: buy 5/15 min after local open when price is 0.5/1 ATR below prior close, TP 0.2/0.3 ATR, stop 2/3 ATR, out at the close (wgap.py; the earlier intraday grid only looked 30-180 min before the close) | FAIL: 16/16 versions lose in 2012-19, win 60-79%, no better than random up-trend days |

## Run 3 (from Dec 3 22:45 UTC, nonstop rounds)

Round 1, improve 3-down quick (r3a.py grid: signal 3-down / 3-down + IBS<0.5 / <0.3, calm filter, TP 0.2-0.4, stop 2/3, per market;
design = 1990-2011 daily + 2012-19 minute, test = 2020-23 and 2024+ minute):
- Best on design: same rule with TP 0.4 ATR (stop 3). Test eras also better (r3b.py):
  TP 0.3: 1990-2011 +$60/yr dd $350 | 2012-19 +$68 dd $312 | 2020-23 +$96 dd $84 | 2024+ +$164 dd $130, win 92-94%
  TP 0.4: 1990-2011 +$90/yr dd $382 | 2012-19 +$85 dd $273 | 2020-23 +$114 dd $113 | 2024+ +$215 dd $175, win 90-93%
- IBS and calm filters, stop 2 ATR: worse. Picking markets by design results (drop AUS/HK/USTEC) made the test eras WORSE -> keep all 8.
- Honest caveat: in 2024+ random up-trend entries with the same exits make about as much (median +$151-237/yr); the rule's edge over random is in 1990-2023.
- TP 0.4 variant added as SHADOW paper (ledger_down3_quick04.json).
- Round 2 (r3c.py): enter 30/60/120 min before the close when 2 down closes + price below yesterday's close: FAIL. No better than the close entry (TP 0.4 T-30: $69/$69/$212 per yr 2012-19/2020-23/2024+, 2012-19 drop $402).
- Round 3 (r3d.py): 3-down quick frozen on 15 commodity ETFs (gold, silver, oil, gas, copper, grains, metals, miners): FAIL. 2012-23 positive 7/15, 2024+ 4-6/15, totals negative; only GLD/CPER/UNG positive (not consistent with random).
- Round 4 (r3e.py): global breadth dip for US500/USTEC (3-4 of 6 non-US indices with 2 down closes, optionally US down too): FAIL, about random and below plain 3-down on US500+USTEC (TP 0.4: 1991-2011 +$65/yr dd $132, 2012-19 +$11, 2020-23 +$48, 2024+ +$94).
- Round 5 (r3f.py):
  - Split exit (half size TP 0.3 + half size TP 0.8, i.e. the two existing 3-down shadow rules at half size each): best profit per drop so far. 1990-2011 +$121/yr dd $355 | 2012-19 +$117 dd $292 | 2020-23 +$110 dd $124 | 2024+ +$284 dd $148, win 88-91%. Not a new rule (both halves already on shadow paper), a sizing choice for real money.
  - Cost stress (all spreads x1.5 / x2): TP 0.4 still +$65/$113/$202 per yr at x1.5 and +$46/$101/$188 at x2 (2012-19/2020-23/2024+). TP 0.3: +$57/$94/$151 at x1.5, +$34/$83/$147 at x2. Survives.
  - US30, Russell 2000, STOXX50 daily 1990-2026 frozen: weak (US30 +$5-12/yr 2012-23 ~ random; Russell and STOXX50 negative 1990-2011). Not added.
- Round 6 (r3g.py), 3-down TP 0.4:
  - Month-of-year: Jul and Oct lose in 1990-2011; skipping them makes 2012-26 WORSE (+$60/$101/$189 vs +$85/$114/$215). FAIL.
  - VIX above VIX3M (backwardation, prior close): only 67 of 1,074 trades, avg $0.56/trade vs $1.66 in contango. Skipping them: +$68/$135/$195 per yr, drops $225/$78/$128 (vs $273/$113/$175). Lower drops but less profit in 2 of 3 eras, VIX3M only from 2006 (no frozen old-year test). Not adopted.
- Round 7 (r3h.py): 3-part exit (thirds at TP 0.3 / TP 0.8 / first close above prior high) vs 2-part 0.3/0.8: similar profit (+$140/$123/$109/$261 vs +$121/$117/$110/$284 per yr), win falls 88-91% -> 83-85%, 2012-19 drop $325 vs $292. Not better; keep 2-part. (Single add at -1 ATR was already tested and failed in run 1.)
- Round 8 (r3i.py): trades entered on a 4th/5th down day are not consistently better (4-down avg -$1.22/trade in 2012-19). Doubling the lot on 4+ down days raises the 2012-19 drop to $394 (vs $273) and 2020-23 to $197 (vs $113) for little extra profit. FAIL.
- Round 9 (r3j.py): pause an index 5-40 days after a losing 3-down trade: mixed and small (5-10 days: 1990-2011 +$94-98 dd $316 vs +$88 dd $372; 2012-19 +$78-79 dd $282 vs +$85 dd $273; 2024+ dd $109 vs $175). Not adopted. Paper: added a 'split (half 0.3 + half 0.8)' view per index to the robust_dip dashboard group.
- Round 10 (r3k.py), 3-down TP 0.4: when several indices fire on the same day, buy only the 2 with the biggest 3-day drop in ATR units.
  All signals: 1990-2011 +$88/yr dd $372 | 2012-19 +$85 dd $273 | 2020-23 +$114 dd $113 | 2024+ +$215 dd $175
  Weakest 2:   1990-2011 +$99/yr dd $248 | 2012-19 +$77 dd $188 | 2020-23 +$103 dd $84  | 2024+ +$191 dd $179
  Mildest 2 (control): +$84 dd $271 | +$76 dd $225 | +$108 dd $78 | +$181 dd $182. Weakest beats mildest on drop in old years.
  Useful risk rule for a small account (max 2 new orders a day, weakest first): cuts old-year drops by a third for ~10% less profit. Not a new edge.
- CORRECTION to round 10: ranking all 8 indices by the same-day drop uses the US close, which comes AFTER the Asia/Europe orders -> look-ahead. Round 11 uses only causal rules.
- Round 11 (r3l.py, r3m.py): split exit (half TP 0.3 + half TP 0.8, stop 3) on 3-down, 8 indices, with a CAUSAL cap of 2 new signals per day taken in close-time order (AUS, JP, HK, UK, GER, FR, US500, USTEC):
  1990-2011 +$102/yr dd $300 | 2012-19 +$88 dd $264 | 2020-23 +$101 dd $123 | 2024+ +$254 dd $135, win 88-92%.
  Random-day versions with the same cap and exits: 1990-2011 +$12 to +$56 dd $405-646 | 2012-19 +$11 to +$94 dd $456-537 | 2020-23 -$24 to -$102 | 2024+ +$16 to +$248.
  Uncapped split: +$118 dd $352 | +$117 dd $292 | +$110 dd $124 | +$284 dd $148. Fixed drop thresholds (>=2-3 ATR) instead of a cap: too few trades, weak.
  PASS as a real-money CANDIDATE (sizing of the existing 3-down rule, all gates incl. drop < $400). Shadow paper: candidate_paper.py (ledger_candidate.json, dashboard group robust_candidate), start Dec 4.
  Honest note: replaying the candidate on Yahoo daily bars Jun 1 - Dec 3 2026 gives -$83 (82 half-trades, 16 stops; JP225 -$54, GER40 -$27, USTEC +$31).
- Round 12 (r3n.py): keep the split EA under $400 at Exness MIN lots. US500 0.14 lot (~$1,020) and USTEC 0.05 lot (~$1,250) are 2-2.5x the $500 half, so the plain split at min lots has drops $474/$544/$190/$216 (1990-2011/2012-19/2020-23/2024+; MT5 tester showed $493).
  Fix: US500/USTEC trade ONE min-lot order, TP 0.4 ATR (others keep the $500 split):
    no cap: +$116/$123/$125/$267 per yr, drops $367/$274/$137/$144, win 88-91%
    max 2/day (close order): +$97/$96/$126/$247, drops $324/$230/$107/$135
  EA updated to v1.10 (mt5/TA_Down3Q_EA.mq5): single-order mode when min-lot notional > 1.5 x InpNotional. Candidate paper updated the same way. Needs a new MT5 tester run to confirm.
- Round 12b (r3o.py): MT5 thread found GER40 (~$2,000 per min lot) and JP225 (~$1,250) also fall into single mode; my round 12 test had them as $500 splits. Re-test at real Exness min-lot sizes:
    US+GER+JP single: +$131/$128/$145/$245, drops $391/$296/$157/$316 (GER40 alone: drop $366 old, $323 2024+)
    US+JP single, GER40 skipped: +$105/$101/$160/$236, drops $336/$285/$108/$133  <- chosen
    US single, GER+JP skipped: +$95/$75/$130/$190, drops $344/$243/$79/$83
  EA v1.11: skip an index when its min lot is worth > 3 x InpNotional (GER40). Candidate paper: JP225 single at $1,250, GER40 skipped.
  Note: MT5 tester Jul 8 - Dec 3 2026 was net negative (-$172 with v1.10), same weak recent stretch as the Jun-Dec paper replay.
  Threshold later set to 3.5 x $500 = $1,750 (USTEC min lot reached $1,361-1,500 in the tester). Same result: only GER40 skipped; paper and Python unchanged.
- Round 13 (r3p.py), expectations for the min-lot candidate (US500/USTEC/JP225 one min-lot order TP 0.4, GER40 off, others $500 split; 1991-2011 daily, 2012-26 minute):
  6-month P&L negative 32% of the time in 1991-2011 and 22% in 2012-26; worse than -$80 in 4-8% of windows, worse than -$170 in 1-2%; worst 6 months -$263 / -$244.
  12-month windows negative 20-24% of the time, worst -$299. Losing calendar years: 1991, 1994, 1998, 2002, 2004, 2008, 2010, 2015, 2018, 2022 (10 of 36; worst -$118 in 2010).
  So the -$83 paper replay (Jun-Dec 2026) and the MT5 tester's -$172 (Jul-Dec 2026) are a bad but not unusual stretch (about the worst 2% of 6-month windows for -$172).

### Round 14 (Dec 4 ~21:30 UTC), all FAIL, candidate unchanged
- 14a `r3q.py`: per-index yearly P&L at real min lots. No index is weak in every era; 2026 weakness is spread out (FR40 -$13 only loser). Rule "pause an index when its own trailing 6/12/24-month P&L < 0" cuts profit in every era (e.g. 2024+ $236 -> $196/yr) and does not lower the worst drop consistently (1990-2011 drop $336 -> $392). Not adopted.
- 14b `r3r.py`: tradingagents candle brain (`tradingagents/analytics/candles.py`, 21 patterns + 8 context tags) on the signal day. No pattern helps in all four eras. "Skip low-volatility days" beats random skips in 1990-2011 and 2024+ but loses to random in 2012-19 (+$50 vs ~+$74/yr). Skipping three black crows / inside bars / wide-range days: mixed. Not adopted.
- 14c `r3s.py`: US500 buy Friday close after a down week, exit Monday close or TP 0.3 ATR (daily ^GSPC 1990-2026, 0.14 lot, 0.6 pt cost): about $0/yr before 2024, only 2024+ positive. Fail.
- Data: daily Yahoo official closes (no intraday timezone issue); minute engine is the DST-fixed histdata set used in rounds 1-13 (anchor checks passed then, unchanged files).

### Round 15 (Dec 4 ~22:00 UTC): oil brain on USO 3-down quick, FAIL
- `r3t.py`: tradingagents oil brain (`analytics/oil.py`: carry, OVX rank, 3-2-1 crack, Brent-WTI spread, XLE vs WTI, WTI trend), features lagged 1 day, on USO 3-down split TP 0.3/0.8, $1k, 2007-26.
- Plain USO 3-down: -$12 / +$23 / -$84 per yr (2007-15 / 2016-23 / 2024+), drop $400 in 2024+.
- Only "Brent-WTI spread wide" stays positive in all three eras, but only +$16 / +$12 / +$2 per yr on 8-43 trades. Random subsets match it 1 in 40, and it was the best of 9 tags tried, so it is likely luck. Too small to matter. Not put on paper.

### Round 16 (Dec 4 ~21:30 UTC): trend and US-cue filters, FAIL
- `r3u.py`, real min-lot candidate.
- Only taking 3-down signals above the 50-day average cuts the 1990-2011 drop ($336 -> $143), but profit falls in every era (2012-19 $101 -> $20/yr, 2024+ $236 -> $118).
- Asia/Europe entries filtered by the previous US session (down day, up day, or < -1%): every version earns less than the base in all eras. Not adopted.
- US30 was already weak in round 5, so it was not re-run.

### Round 17 (Dec 4 ~21:30 UTC): 3-down quick split on crypto daily (Binance), FAIL
- `r3v.py`: Binance daily 00:00 UTC bars (`bin_daily.pkl`), BTC/ETH plus 10 other coins, $1k notional, 0.02% cost BTC/ETH and 0.1% others, eras 2018-19 / 2020-23 / 2024+.
- BTC: -$1 / +$22 / +$88 per yr, drop $453. ETH: -$378 / +$174 / +$50, drop $778.
- 7 of 12 coins have a drop over $400. Most coins beat random entries in all eras only 0-2 times out of 10 (best XRP 4/10, TRX 3/10).
- The rule has no crypto edge beyond buying any up-trend day. Not on paper. BTC_WKND_BAND stays the only robust crypto rule.

### Round 18 (Dec 4 ~21:45 UTC): one add for the candidate, FAIL on drop gate
- `r3w.py`: real min-lot candidate plus one same-size add at -1.0 or -1.5 ATR. TP and 3 ATR stop are measured from the average price (eng2 basket); daily replay for 1990-2011.
- Base check reproduces exactly: +$105 / +$101 / +$160 / +$236 per yr, drops $336 / $285 / $108 / $133.
- Add at -1.0: +$110 / +$135 / +$177 / +$305, but drops $627 / $438 / $150 / $184.
- Add at -1.5: +$132 / +$115 / +$172 / +$292, drops $452 / $487 / $152 / $182.
- Both break the $400 drop gate, and profit per $ of drop is no better than without the add (worse in 2012-19). Random entries with the add lose up to $1,123 in drops. Not adopted.
- Next-day limit entry (0.5 ATR below the close) was not run this round; it needs an engine change.

### Round 19 (Dec 4 ~21:50 UTC): limit entry below the close, FAIL
- `r3x.py`: buy limit 0.3 or 0.5 ATR below the 3-down close, live until price first bounces to the TP (eng2: near-zero first order plus a full-size add).
- Limit -0.3: +$1 / +$62 / +$69 / +$96 per yr, drop $455 in 1990-2011.
- Limit -0.5: -$10 / +$34 / +$58 / +$83 per yr, drop $430 in 1990-2011.
- Both are far worse than buying at the close (+$105 / +$101 / +$160 / +$236). The best bounces start right at the close, so waiting for a lower price misses them. Not adopted.

### Round 20 (Dec 4 ~21:55 UTC): turn-of-month tilt, FAIL
- `r3y.py`: candidate signals on the last 4 or first 3 trading days of the month (TOM) vs other days.
- Average P&L per TOM trade vs other days: 1990-2011 +1.52 vs +1.59, 2012-19 -0.29 vs +1.70, 2020-23 +1.94 vs +1.98, 2024+ +2.50 vs +1.68. TOM is only better in 2024+.
- 1.5x size in TOM is no better than 1.5x on random days.
- Pre-holiday was already tested in run 2 (`wholi.py`, fail). Not adopted.

### Round 21 (Dec 4 ~22:05 UTC): mirror short (3 up closes below the 200-day), FAIL
- `r3z.py`: same sizes and exits as the candidate, short side only.
- Short only: +$17 / -$35 / +$60 / -$247 per yr, drops $865 / $389 / $346 / $790. Barely better than random shorts.
- Adding it to the long candidate raises every drop (1990-2011 $336 -> $606, 2024+ $133 -> $536) and turns 2024+ negative.
- Shorts are also not halal by the majority view. Not adopted.

### Round 22 (Dec 4 ~22:10 UTC): gold/silver 3-down quick at Exness min lot, FAIL
- `r3aa.py`: GLD scaled to 1 oz (~$4,000) and SLV to 0.01 lot silver (~$2,500); split TP 0.3/0.8, stop 3 ATR; 2005-11 / 2012-23 / 2024+.
- Gold: +$229 / +$41 / +$43 per yr, drops $332 / $313 / $432. It beats random entries before 2024 but loses to random in 2024+ (+$43 vs +$177 to +$415), and the 2024+ drop breaks the $400 gate.
- Silver: +$39 / -$5 / +$190 per yr, drop $435. Fail.
- Confirms round 3 (commodity ETFs at $1k). The 1 oz minimum lot is too big for $1k.

### Round 23 (Dec 4 ~22:20 UTC): relative-value dips (index lagging its peers), FAIL
- `r3ab.py`: buy an index when its 3-day move is 1.0, 1.5 or 2.0 ATR worse than its peers' average, causal peer values, above the 200-day average, candidate sizes and exits.
- Results per yr for 1990-2011 / 2012-19 / 2020-23 / 2024+:
  - 1.0 ATR: +$29 / +$114 / -$51 / +$67, drops up to $883.
  - 1.5 ATR: +$36 / +$11 / -$16 / +$21.
  - 2.0 ATR: +$21 / +$13 / -$2 / +$54.
- All are negative in 2020-23 and only slightly better than random. Far weaker than plain 3-down. Not adopted.

### Round 24 (Dec 4 ~22:30 UTC): add 10 US mega-cap stock CFDs, FAIL
- `r3ac.py`: 3-down quick split on AAPL MSFT NVDA AMZN GOOGL META TSLA JPM XOM WMT (list fixed in advance), $500 per signal, max 2 new stock signals a day, 0.05% cost.
- Stocks alone: +$68 / +$172 / +$334 / +$148 per yr (1999-2011 / 2012-19 / 2020-23 / 2024+). Random up-trend entries on the same stocks make about the same ($62-120, $145-223, $222-295, $81-231). The profit is the stocks' rise (and survivorship: these are today's winners), not the dip signal.
- Candidate plus stocks: the 2012-19 drop rises to $490, over the $400 gate.
- Stock CFDs are also not halal (CFD). Not adopted.

### Round 25 (Dec 4 ~22:40 UTC): trailing exits, no change
- `r3ad.py`: eng2 trade management on the real min-lot candidate (minute data 2012-26 only; the daily replay can't simulate trailing).
- Trailing after the TP is touched:
  - Trail 0.1-0.2 ATR: +$101-106 / +$162-163 / +$245-258 per yr vs base +$101 / +$160 / +$236, about the same drops. A small gain that could be noise, and it can't be checked on 1990-2011.
  - Trail 0.3-0.4 ATR: 2020-23 gets worse (+$137-148) and the win rate falls to 80-90%.
- Trailing stop of 1.0-2.0 ATR instead of the fixed 3 ATR stop: win rate falls to 65-82% and profit falls in every era. Fail.
- Not adopted: the candidate keeps fixed TPs, which are also simpler for the EA.

### Round 26 (Dec 4 ~22:45 UTC): overnight hold on 8 indices, FAIL
- `r3ae.py`: buy the cash close, sell the next cash open, using Yahoo daily official open/close, real min-lot notionals and full Exness spread.
- Data warning: Yahoo daily opens are often just the previous close for ^GSPC (42% of days), ^NDX (30%), ^FTSE (68%) and ^AXJO (36%), so their overnight numbers are unreliable. GER/FR/JP/HK are clean. The minute data was not used this round.
- All up-trend nights: +$186 to +$382 per yr, but win rate only 37-46% and drops $407-732. It breaks the drop gate and is the opposite of Hazza's many-small-wins style.
- Down days only: +$61 / +$138 / +$116 / +$52 per yr, the same as random nights of the same count. Fail.
- The existing USTEC overnight paper bot is unchanged.

### Round 27 (Dec 4 ~22:50 UTC): weekday check, no change
- `r3af.py`: candidate average P&L per trade by signal weekday, for 1990-2011 / 2012-19 / 2020-23 / 2024+.
- No weekday is worse in every era.
  - Friday: -0.87 / +0.46 / +2.10 / +1.70.
  - Wednesday: +0.66 / +2.20 / +0.26 / +0.86.
  - All days: +1.57 / +1.05 / +1.97 / +1.94.
- With no consistent weak day, a weekday skip or a Friday-close exit has nothing to fix, so neither was run. Not adopted.

### Round 28 (Dec 4 ~23:10 UTC): paper bot vs backtest parity, 1 fix applied
- `r3ag.py`: candidate_paper.py replayed (Yahoo daily, Jun 2025 - Nov 2026) vs the minute engine's signal days (max 2/day). Only 47 of 82 signal days match.
  - Cause: the paper reads Yahoo official closes, while the backtest and the MT5 EA use the CFD price at decision time. Day up/down signs agree only 90-97% per index (dates line up, no DST shift), so a 3-down pattern differs about 1 time in 4 or 5. This is not a bug. The EA follows CFD prices, so it should track the minute backtest more closely than the paper does.
- `r3ah.py`: the exact paper logic on full Yahoo history gave +$85 / +$67 / +$25 / +$159 per yr, below the backtests. The main gap is that the paper filled every TP/stop at the exact level, even when the next day opened beyond it.
  - With gap fills at the open: +$116 / +$94 / +$64 / +$231 per yr.
  - `r3ai.py`: the daily replay engine over 2012-26 gives +$122 / +$96 / +$251, close to the minute engine's +$101 / +$160 / +$236.
- FIX: `candidate_paper.py` (backup `.bak_r28`) now keeps the Yahoo open and fills a TP/stop at the open when the open gaps through it, like the engines and a real MT5 TP/SL order. It ignores Yahoo opens that just equal the prior close (bad data on ^GSPC/^NDX/^FTSE/^AXJO). Jun 2025 - Dec 2026 replay: $135 -> $235. The live ledger (start Dec 4) is unchanged at $0.
- Small engine difference noted: the backtest lets one half re-enter while the other half is still open; the paper blocks the index until both halves close. Effect is small (+$73-178 vs +$85-159/yr in the same simple sim).
- The remaining 2020-23 gap (+$64 paper-style vs +$96 to +$160 backtest) comes from Yahoo daily bars missing opens on 4 indices plus the close-time price difference. Expect the paper to read a bit worse than the backtest.

### Round 28b (Dec 4 ~23:30 UTC): paper bot now decides at the backtest/EA decision time
- `candidate_paper.py` (backup `.bak_r28b`; copy in `paper/`) plus a new `dec5m.py`. Signals, entries and the 200-day/ATR inputs now use the index price at the backtest decision time from Yahoo 5-minute bars (last ~60 days): 15:55 NY for US500/USTEC, 14:55 Tokyo, 15:55 Sydney/HK, 16:25 London, 17:25 Paris/Berlin. Older days keep the official close.
- Exits now follow the 5-minute path. Inside a bar the stop is assumed first; a gap through a level fills at the bar open.
- Day up/down agreement with the minute backtest's CFD bars, over 44-45 overlapping days:
  - Decision-time price: 91-100% (SPX 96%, NDX 100%, UK 95%, JP 100%, FR 100%, AUS 91%, HK 100%, GER 100%).
  - Official close (before the fix): 86-100%.
- Signal-day match over the overlap window (Sep 15 - Oct 30 2026, the only period with both 5-minute and minute data): 5 of 6. The one miss is US500 taken Sep 30 by the paper vs Oct 1 by the engine, a near-flat day. Before the fix the match was 47 of 82 (57%) over 12 months.
- Replay Sep 15 - Dec 4 2026: -$171. This matches the MT5 tester's -$172 for Jul-Dec, so paper, EA and backtest now line up.
- The live ledger (start Dec 4) is still at $0, and the dashboard runner runs it fine.

### Round 29 (Dec 4 ~23:45 UTC): gap fills for the other shadow dip bots
- `robust_dip_paper.py` (backup `.bak_r29`): `yahoo()` now keeps the open. `bot()` fills a stop/TP at the open when the open gaps through it, ignoring Yahoo opens that equal the prior close (bad data). Turn it off with `RD_GAPFILL=0`. mixA_paper.py uses `bot()`, so it gets the fix too.
- Replay Jun 2025 - Dec 2026, all indices summed, without vs with gap fills:
  - wr10: $592 -> $653
  - down3: $378 -> $416
  - down3q: $12 -> $106
  - down3q4: $94 -> $170
  - cvr3: $9 -> $9 (no target)
- So the old paper rows were understating the quick dips.
- pension_paper.py was left as is: its own backtest used exact levels with the stop first, and its US500 Yahoo opens are mostly the prior close anyway.
- Live ledgers re-run fine at 22:55 UTC (all start Dec 2-4, still flat).
- Mishap: one patch attempt briefly left `yahoo()` returning nothing. It was caught in the replay and fixed within minutes; no ledger was written in between (files last written at 22:22).

### Round 30 (Dec 4 ~23:55 UTC): other shadow dip bots on decision-time prices
- `robust_dip_paper.py` (backup `.bak_r30`): `bot()` now replaces the official close with the index price at the backtest/EA decision time (`dec5m.py`, Yahoo 5-min, last ~60 days) for signals and entries. Turn it off with `RD_DECPX=0`. US30 and STOXX50 were added to `dec5m.DEC` (15:55 NY, 17:25 Berlin). Exits stay on daily bars, with the round 29 gap fills.
- `r3aj.py`: 3-down (TP 0.8) signal days vs the minute engine, Sep 15 - Oct 30 2026.
  - Official closes: 4 of 6 engine signals matched, plus 4 extra.
  - Decision-time prices: 6 of 6 matched, plus 1 extra (UK100 Sep 24, also extra in the candidate).
- mixA (uses `bot()`) gets the same fix. Live robust_dip and mixA ledgers re-ran fine at 23:02 UTC (still flat). pension_paper.py is unchanged.

### Round 31 (Dec 5 ~00:00 UTC): chance of hitting the -$300 paper kill
- `r3ak.py`: monthly block bootstrap (10,000 paths) of the real min-lot candidate's closed-trade P&L. Months are drawn from all of 1991-2026, or from one period only.
- All years: kill hit within 6 months 0.8%, within 12 months 1.4%. Up after 12 months 84% of the time, median +$139, worst 5% below -$107.
- 2012-26 months only: 0.0% / 0.1%; up 88%, median +$149, worst 5% below -$59.
- 1991-2011 months only: 1.4% / 2.7%; up 81%, median +$132, worst 5% below -$151.
- Caveat: this uses closed trades only. Open losses can push the live total lower for a while, so the real kill risk is somewhat higher.
- Plain words: in about 1 year in 6 the candidate ends the year down; hitting -$300 within a year is rare (about 1-3%). The advice is unchanged: paper first.

### Round 32 (Dec 5 ~00:10 UTC): kill chance with open losses included
- `r3al.py`: the paper-logic simulation with gap fills on daily Yahoo data 1990-2026, with equity marked to market every day (open trades valued at the close).
- Worst marked drop vs worst closed-trade drop, by era:
  - 1990-2011: $296 vs $293
  - 2012-19: $318 vs $323
  - 2020-23: $180 vs $188
  - 2024+: $254 vs $267
- Open losses add little because positions are short and the stop is fixed.
- Monthly block bootstrap on the marked equity: -$300 kill within 6 months 0.4-0.8%, within 12 months 1.4-2.1%. Up after 12 months 79-81% of the time, median about +$127, worst 5% below -$114 to -$151.
- Same picture as round 31 (closed trades). Advice unchanged.

### Round 33 (Dec 5 ~00:25 UTC): candidate vs Mix A head to head. Mix A is the better tradingagents pick
- `r3am.py`: both run on the same daily Yahoo paper logic (robust_dip_paper `bot()` with full 1990-2026 history; candidate via the r3ah sim), with and without gap fills, at real min lots.
- Per yr for 1990-2011 / 2012-19 / 2020-23 / 2024+, with gap fills:
  - Mix A: +$234 / +$232 / +$136 / +$375, worst drops $244 / $200 / $276 / $222, win 82-88%, 54-77 trades/yr.
  - Candidate: +$115 / +$94 / +$64 / +$231, worst drops $293 / $323 / $188 / $267, win 86-90%, 73-109 trades/yr.
  - 50/50 blend: +$175 / +$163 / +$100 / +$303, worst drops $226-258.
- Without gap fills the order is the same (Mix A +$129 to +$335 vs candidate +$25 to +$159).
- Mix A makes about twice the profit with a smaller worst drop in 3 of 4 eras. It was picked on 1990-2011 but holds on unseen 2012-26. The candidate's stronger minute-data numbers do not carry over to daily official-price bars as well.
- Pick: Mix A (7 bots at min lots: %R10 US500, 3-down quick US500, 3-down USTEC/UK100/JP225/FR40, Turn of Month US500) is the tradingagents real-money pick after paper. The candidate stays on shadow paper for comparison.

### Round 34 (Dec 5 ~01:35 UTC): Mix A deep checks, no change
- `r3an.py`, daily paper logic with gap fills. All 7 bots: +$234 / +$232 / +$136 / +$375 per yr, drops $244 / $200 / $276 / $222.
- Each bot alone is positive in nearly every era. The 3-down USTEC bot is the biggest contributor ($36-134/yr). JP225 (-$6 in 2020-23) and FR40 (-$12 in 2020-23) are the weakest.
- Leave-one-out: dropping any single bot never improves profit per $ of drop in all four eras. Keep all 7.
- Bootstrap (closed trades, monthly blocks, 10,000 paths): -$400 Mix A kill within 6 months 0.1%, within 12 months 0.3%. Up after 12 months 91% of the time, median +$247, worst 5% below -$65.

### Round 35 (Dec 5 ~01:55 UTC): Mix A holds on minute CFD data
- `r3ao.py`: Mix A's six minute-tradable bots on the minute CFD engine (histdata, DST-fixed, decision times per prep.CFG) at Mix A's min-lot sizes. The Turn of Month US500 bot uses daily data.
- Mix A on minute data (2012-19 / 2020-23 / 2024+): +$146 / +$182 / +$437 per yr, drops $274 / $127 / $76, win 84-89%.
- Mix A on the daily paper logic: +$232 / +$136 / +$375, drops $194 / $146 / $135.
- Random-day versions of the minute bots (plus the real TOM bot): +$75 to +$111 / +$38 to +$121 / -$2 to +$267, drops $188-425. Mix A beats every random run in every era.
- Weak spot: 3-down USTEC made $0/yr in 2012-19 on minute data, with a $274 drop. It is positive after that.
- Mix A stays the tradingagents pick.

## Run 3 round 36: 3-down USTEC weakness and unseen indices (r3ap.py)
- 3-down USTEC (TP 0.8 ATR, stop 3) lost in 2012, 2015 and 2016 on minute CFD data; 2017-26 every year positive. No TP/stop variant (0.3-1.2 ATR, stop 1.5/3) fixes 2012-19 (all -$16 to +$25/yr per $1k). Keep as is; it is the weak leg of Mix A.
- Frozen 3-down rule on unseen GER40 / AUS200 / HK50 (per $1k notional, 2012-19 | 2020-23 | 2024+): GER +38 | (data hole) | +37; AUS +24 | +22 | -2; HK +5 | +38 | +55. Random days: GER ~+2, AUS ~+28 | -39 | +8, HK ~+33 | -18 | +18. Mildly positive, beats random in some eras only. No new bot; pick unchanged (Mix A).

## Run 3 round 37: Mix A weak-leg check (r3aq.py)
- Half weight on 3-down USTEC is impossible (already min lot). Minute CFD data, 2012-19 | 2020-23 | 2024+:
  - Mix A as is: +146 | +182 | +437 per yr, drop 274 | 127 | 76
  - Without USTEC leg: +146 | +93 | +298, drop 118 | 140 | 76
  - USTEC swapped for 3-down GER40: +184 | +74 | +335, drop 118 | 140 | 158
- Dropping/swapping only helps the 2012-19 drop and costs $90-140/yr after 2020. Not better in every era, so the 1990-2011 daily check was skipped. Mix A unchanged.

## Run 3 round 38: Mix A cost stress (r3ar.py)
- Minute CFD legs with spread+slip multiplied (2012-19 | 2020-23 | 2024+, per yr / worst drop):
  - x1: +146 | +182 | +437, drop 274 | 127 | 76
  - x2: +107 | +179 | +423, drop 328 | 127 | 81
  - x3: +98 | +176 | +420, drop 330 | 127 | 82
  - x5: +72 | +156 | +386, drop 393 | 127 | 83
- Still profitable in every era at 5x costs; drop stays under $400. Late entry was not simulated bar by bar; a 1-2 minute delay is roughly covered by the extra cost. Mix A unchanged.

## Run 3 round 39: Mix A missed entries (r3as.py)
- Minute CFD data, 2012-19 | 2020-23 | 2024+ (per yr / worst drop):
  - Base: +146 | +182 | +437, drop 274 | 127 | 76
  - Skip 10% of entries at random: +126-135 | +154-167 | +379-389, drop up to 297
  - Skip 25%: +101-117 | +126-134 | +304-386, drop up to 305
  - Skip 50%: +91 | +92-115 | +216-256, drop up to 313
  - Enter one session late instead: +21 | +150 | +242, drop 663 | 161 | 152 (FAILS the $400 limit)
- Lesson: a missed entry should be skipped, never caught up the next day. TA_MixA_EA already does this (it only enters within InpEntryWinMin=15 minutes after the cash close). No change needed.

## Run 3 round 40: Mix A kill switch and pause rule (r3at.py)
- Closed-trade P&L from every monthly start (minute data 2012-26: 166 starts; daily paper logic 1990-2026: 425 starts): a -$300, -$400 or -$500 kill (P&L since start) never fired. The worst drops ($255-276) all came after profits had built up, so P&L since start never went below -$300.
- "Pause 20 days after a $200 drop from peak": almost never triggers and changes nothing (+143 vs +146/yr 2012-19 minute; +140 vs +136/yr 2020-23 daily).
- Daily paper logic 1990-2011: +$236/yr, worst drop $261.
- Keep the EA's -$400 kill as a safety net only. No pause rule.

## Run 3 round 41: Mix A plus a crypto day bot (r3au.py)
- tradingagents' own T1 BTC Williams (0.01 BTC) and T2 ETH Williams (0.1 ETH), frozen daily3_paper.py rules, Binance daily. 2018-23 | 2024+ (per yr / worst drop):
  - Mix A (daily paper logic): +119, drop 312 | +372, drop 225
  - T1 alone: +64, drop 260 | +135, drop 283
  - T2 alone: +61, drop 192 | +14, drop 192
  - Mix A + T1: +183, drop 246 | +507, drop 377
  - Mix A + T2: +180, drop 281 | +386, drop 326
- Monthly correlation with Mix A is about 0 (T1 -0.01, T2 0.02). In Feb-Apr 2020 Mix A lost $210 while T1 made $54 and T2 $20.
- Adding either lowers the 2018-23 drop but raises the 2024+ drop ($225 to $326-377). Not better in every era, and Binance history starts in 2017 (no unseen years). Mix A unchanged; T1/T2 stay on their own paper ledgers.

## Run 3 round 42: Mix A by calendar (r3av.py)
- Daily paper logic, trade P&L by exit month, 1990-2011 vs 2012-26: no month is negative in both spans (Aug -$96 then +$97; Feb +$612 then -$112; Oct +$248 then -$97).
- Quad-witching weeks: +$2.8 and +$3.8 per trade (normal is +$4.4 and +$3.6). US holiday weeks: +$7.9 and +$3.5 per trade. Nothing to skip.
- FOMC/CPI/NFP already tested on Nov 30 (no help). Mix A unchanged.

## Run 3 round 43: IBS < 0.1 plus new 5-day low (r3aw.py) - FAIL
- Buy at decision time when the close is in the bottom 10% of the day range and below the prior 5-day low (above 200-day). TP 0.3/0.5 ATR, stop 3 ATR, max 5 days. Per $1k notional.
- US500: +$4-6/yr 2012-19, -$9 to $0 2020-23, +$24-37 2024+; random days give the same (+$4-6 | -9 to +8 | -24 to +23).
- USTEC: +$6-11 | +$12-32 | +$20-36; random days +$1 to -9 | +$19-26 | +$16-37. Not better than random.
- Other 6 indices: mostly -$13 to +$9/yr. Daily 1990-2011: +$8-17/yr per $1k.
- Too rare and no better than random. Nothing to paper.

## Run 3 round 44: gap-down open recovery intraday (r3ax.py) - FAIL
- Open gaps > 0.5 ATR below the prior decision price (above 200-day): buy 5 min after the session open, TP 0.2/0.3 ATR, stop 1 ATR, exit at decision time. Open spread US500 0.6, USTEC 2.5 pt. Per $1k notional, 2012-19 | 2020-23 | 2024+.
- US500: -$9 | -$7 | -$2 /yr (TP 0.2), -$4 | -$10 | -$9 (TP 0.3); win 66-80%. USTEC: -$6 | +$4 | -$15 and -$6 | +$9 | -$3. Random days similar or better.
- Other 6 indices: mostly negative (JP225 down to -$71/yr, AUS200 -$16 to -$36). Matches the earlier gap-fill fail. Nothing to paper.

## Run 3 round 45: Mix A calm-regime 2x sizing (r3ay.py) - not adopted
- Minute legs 2012-19 | 2020-23 | 2024+ (TOM leg 1x):
  - 1x: +146 | +182 | +437 per yr, drop 274 | 127 | 76
  - 2x when ATR% is in its calm bottom third: +201 | +202 | +473, drop 338 | 197 | 135
  - 2x always: +291 | +364 | +875, drop 547 | 254 | 151 (fails $400 in 2012-19)
- Calm-regime trades earn less ($1.87 per trade vs $3.57), so doubling them raises drop more than profit after 2020. Profit/drop worse in 2 of 3 eras. Keep 1x min lot.

## Run 3 round 46: Mix A volatile-regime sizing (r3az.py) - FAIL
- Minute legs 2012-19 | 2020-23 | 2024+:
  - 1x: +146 | +182 | +437, drop 274 | 127 | 76
  - 2x when ATR% in top third: +207 | +251 | +704, drop 428 | 207 | 95 (over $400 in 2012-19)
  - Skip calm (bottom third): +90 | +162 | +401, drop 227 | 99 | 76 (profit/drop worse in 2012-19)
  - Both: +152 | +231 | +668, drop 392 | 194 | 78
  - 2x on random 28% of trades: +188-192 | +216-243 | +503-586, drop 244-341 | 155-188 | 81-135
- Volatile-regime 2x adds about as much as random 2x and breaks the $400 limit. Daily 1990-2011 check not needed. Keep 1x.

## Run 3 round 47: Mix A decision-minute sensitivity, US legs (r3ba_build.py, r3ba.py)
- Minute data rebuilt with decision 15:45 / 15:50 / 15:55 / 15:58 NY (separate files, main data untouched). US legs total (wr10 US500 + 3-down quick US500 + 3-down USTEC), 2012-19 | 2020-23 | 2024+:
  - 15:45: +28 | -5 | +267 per yr, drop 308 | 279 | 63
  - 15:50: +31 | +52 | +247, drop 309 | 237 | 63
  - 15:55: +35 | +98 | +270, drop 274 | 127 | 56
  - 15:58: +50 | +83 | +276, drop 400 | 187 | 57
- wr10 US500 is stable at every minute (+23-42 | +17-25 | +86-92). 2024+ is stable for all legs.
- The 3-down legs in 2020-23 swing with the minute (USTEC -12 to +89/yr), and 3-down USTEC is about $0 in 2012-19 at every minute. The 2020-23 figure at 15:55 (+$98) is on the lucky side; plan on roughly +$50/yr there.
- No change to the pick (the edge stays positive overall at every minute, and 2024+ is steady), but expect less than the 15:55 backtest in choppy years. The EA must keep deciding at 15:55-15:56.

## Run 3 round 48: decision-minute check, UK100/JP225/FR40 3-down legs (r3bb_build.py, r3bb.py)
- Rebuilt at the normal minute, each file gives exactly the main-file result (data build is reproducible).
- 2012-19 | 2020-23 | 2024+ per yr at Mix A min lots, across 4 decision minutes:
  - UK100 (16:15-16:28): +4 to +12 | +6 to +14 | +6 to +23
  - JP225 (14:45-14:58): +28 to +36 | -12 to +16 | +72 to +104
  - FR40 (17:15-17:28): +20 to +26 | +3 to +7 | +14 to +16
- All positive in 2012-19 and 2024+ at every minute; JP225 2020-23 swings around $0. Stable enough. Mix A unchanged.

## Run 3 round 49: Plan A crypto legs on 12 coins (r3bc.py; cost via env C)
- Frozen Plan A legs on Binance daily, per $1k notional per yr, coins positive out of 12 (2018-23 | 2024+):
  - Cost 0.1% per trade: NR4 breakout 12 | 10; Williams 8 | 2; above 50-day trend 12 | 8; random direction on NR4 days 3 | 3.
  - Cost 0.02% per trade (near Exness BTC/ETH spread): NR4 12 | 10; Williams 9 | 7; trend 12 | 8; random 5 | 6.
- BTC itself at 0.02%: NR4 +405 | +279, Williams +707 | +219, trend +534 | +331; at 0.1% Williams 2024+ is -22.
- Plan A is not BTC-only luck: NR4 and the 50-day trend hold on almost every coin. Williams is the weak leg: it only works with very low costs and has faded since 2024. Keep Plan A paper as is; watch the Williams leg.

## Run 3 round 50: NR4 breakout basket on 9 other coins (r3bd.py) - FAIL
- Plan A NR4 rule frozen on ETH, XRP, LTC, BNB, SOL, ADA, DOGE, DOT, LINK at $200 notional each (~$1.8k), 0.1% cost per trade.
- 2018-23: +$525/yr, drop $378, 1 losing year. 2024+: +$79/yr, drop $391, 2 of 3 years losing (2024 -13, 2025 +275, 2026 -32).
- Random direction on the same days: -$37 to -$462/yr, so the entry direction is real, but the edge has mostly faded since 2023 and the drop is near the $400 limit. Both coin halves fade the same way.
- Not added to paper. BTC NR4 in Plan A stays as is; watch it for the same fade.

## Run 3 round 51: Plan A Williams leg on BTC at real Exness cost (r3be.py)
- Exact planA_paper.py formula at 0.01 lot ($6.40/coin spread + 2 bp; both sides hit = 2 costs), Binance daily.
- Williams by year: 2018 +85, 2019 +56, 2020 +110, 2021 -18, 2022 +31, 2023 +94, 2024 +425, 2025 -154, 2026 +95. Rolling 12-month positive 82-86% of days; last 12 months -$71.
- Crypto legs (Williams + NR4 + ETH trend), 2018-23 | 2024+: with Williams +142/yr drop 400 | +404 drop 431; without +82 drop 272 | +279 drop 220.
- At Exness's low BTC cost (unlike R49's 0.1%) Williams still earns, but it doubles the drop. Mixed result (profit/drop better with it in 2018-23, worse in 2024+), so no change to the Plan A paper bot. Watch: if Williams' rolling 12 months stays negative into 2027, consider dropping it.

## Run 3 round 52: candle brain repeat skipped; 20-day-low dip (r3bf.py) - FAIL
- The reversal-candle filter on 3-down days was already tested in round 14b (all 21 candle-brain patterns, no help in every era), so it was not rerun.
- Close at or below the prior 20-day low (above 200-day), buy at decision time, TP 0.3/0.5 ATR, stop 3 ATR, max 5 days, 8 indices, per $1k notional each:
  - All 8, TP 0.3: +15 | +59 | +25 per yr (2012-19 | 2020-23 | 2024+), random days +8 | -14 | +108.
  - All 8, TP 0.5: +33 | +85 | -20, random +38 | -7 | +142.
- Rare (about 3 trades per index per year) and no better than random in 2012-19 or 2024+. Nothing to paper.

## Run 3 round 53: halal Mix A on Shariah ETFs with cash (r3bg.py; env SL, FEE) - FAIL vs holding
- Mix A US rules frozen (wr10, 3-down quick, 3-down, TOM), long only, $1k cash in 4 sleeves of $250, 0.05% spread. SPUS (2020+) and HLAL (2019+) are halal; SPY/QQQ older years are non-halal proxies only. Data: Yahoo daily official closes.
- With a $1 fee per order (IBKR fixed minimum): loses $33-70/yr everywhere; the fee is 0.8% of each $250 trade.
- With $0 fees: SPUS +$14 | +$36 per yr (2020-23 | 2024+), drop $54 | $42; HLAL +$24 | +$34, drop $37 | $35. Random days: about -$9 to +$21. Holding SPUS: +$186 | +$219 per yr (drop $479 | $304); holding HLAL +$204 | +$171.
- The signals beat random a little, but holding the Shariah ETF earns 5-10x more. Confirms the Dec 3 halal finding: for halal money, the monthly SPUS/HLAL plan is better than halal dip trading. Nothing to paper.

## Run 3 round 54: halal monthly plan variants (r3bh.py)
- $136 (500 AED) a month, cash earns 0, month-end 10-month trend with 1% buffer, $1 per trade. Gain over money put in | worst drop of the account:
  - SPY 1993-2018 (non-halal proxy): current 60/40 trend +113% | -7%; 80/20 trend +181% | -11%; 60/40 no trend +99% | -29%; 100% no trend +219% | -48%; 100% trend +275% | -14%.
  - HLAL 2019-26: current +32% | -4%; 80/20 trend +45% | -6%; 60/40 no trend +37% | -5%; 100% no trend +69% | -9%; 100% trend +60% | -9%.
  - SPUS 2020-26: current +25% | -4%; 80/20 trend +36% | -6%; no trend +38% | -4%; 100% no trend +72% | -9%; 100% trend +47% | -8%.
- Variant (b) (dip trades with part of the cash) was not run: round 53 showed halal dip trades lose to fees at $1/order.
- 80/20 with the trend switch earns more than the current 60/40 in every span for about 1.5x the drop. It is a risk choice, not a free improvement, so the plan stays as is (Hazza asked for low risk). Drops look small because monthly deposits dilute them.

## Run 3 round 56: US30 / Russell 2000 - already covered
- Mix A-style dips on ^DJI and ^RUT 1990-2026 were tested frozen in round 5 (line "US30, Russell 2000, STOXX50 daily 1990-2026 frozen: weak"). Not re-run. Research ideas on index dips are now largely exhausted; next rounds move to forward-tracking of the paper bots.

## Run 3 round 57: forward tracking of tradingagents paper ledgers (Dec 5 04:30 UTC)
- All ledgers updated within the last hour (hourly runner) and cover the Dec 4 sessions; no stale bot, no errors, no kill hit.
- Plan A 20k: +$178 (654 AED) in 7 days, worst drop -$101. Far above its backtest pace (~$20 per week at 2x lots); the gain is mostly the BTC/ETH shorts in this week's crypto drop, so treat it as luck, not a sign.
- Index dip bots (robust_dip_paper incl. Mix A and candidate, dca_paper): 0 trades since Dec 2-4. That is correct, not a bug: US500 (SPY 728 vs 200-day 735), USTEC (QQQ 654 vs 685) and JP225 are below their 200-day averages, so the US/JP dip rules are switched off; UK100 and FR40 are above but had no 3-down run (FR40 has 1 down day).
- Expect Mix A to stay quiet while US indices are below their 200-day; the TOM leg also needs US500 above its 200-day.

## Run 3 round 58: Mix A US rules below the 200-day (r3bi.py) - FAIL
- Same frozen rules, only when the index is under its 200-day. Minute CFD, Mix A min lots, 2012-19 | 2020-23 | 2024+:
  - US legs total: +27 | +90 | +74 per yr, drop 164 | 174 | 60 (wr10 alone -6 and -20 after 2020).
  - Random below-200 days: +29 to +42 | -45 to +71 | +14 to +72, drops up to $553.
- Daily 1990-2011 3-down below the 200-day: US500 +$10/yr per $1k (drop $165), Nasdaq-100 +$7/yr (drop $418).
- No better than random days and the old-years Nasdaq drop breaks $400. The 200-day filter stays; Mix A simply sits out while US indices are below it.

## Run 3 round 59: gold and oil ideas already covered - research loop paused
- Gold/silver dips at Exness min lot (round 22) and the oil brain (round 15, plus Nov 28 batch 48) were already tested and failed. No untested tradingagents idea is left on the list that is not a repeat.
- Summary of Dec 5 rounds 36-58: Mix A held every stress test (minute data, 5x costs, missed entries, decision minute, kill switch); every new entry/sizing idea failed or matched random. Real-money pick after paper stays Mix A.
- The research loop is paused here; daily paper triggers keep running.

## Run 3 round 60: bots for when US500/USTEC are below their 200-day (r3bj, r3bj2, r3bk, r3bl) - FAIL
Coordinator's direction (Hazza's standing ask): find tradingagents bots that work while Mix A is idle in US downtrends.
- (1) US dips below the 200-day with tighter TP (0.2/0.3 ATR) and short holds (1/2/5 days), stop 1.5/3 ATR, 4 signals (3-down, 2-down, IBS<0.1, %R10), US500/USTEC minute CFD 2012-26: 48 variants, almost all within +-$20/yr per $1k. The two best (US500 3-down TP 0.3 hold 2 days: +9 | +20 | +11; USTEC 3-down TP 0.3 stop 1.5 hold 1 day: +2 | +13 | +23) were re-tested frozen on unseen daily 1990-2011: US500 -$12.7/yr (same as random); USTEC +$3.3/yr with a $349 drop (2000-02 +$325 but tiny elsewhere). Fail.
- (2a) UK100/FR40/JP225/GER40/AUS200/HK50 3-down legs only on days when the index is above its own 200-day and US500 is below: rare (54-184 qualifying days in 14 years), all six together -$4 | -$8 | -$22 per yr, worse than random. Fail.
- (2b) Gold (GLD, per $1k) 3-down above its own 200-day while US500 is below its 200-day, TP 0.3 ATR: 2005-11 +$197 total (33 trades, 97% wins, beats random), 2012-23 +$41 (8 trades), 2024+ -$32 (3 trades). Too few trades and 2024+ negative. Fail (could be watched, not papered).
- (3) Mix A plus new legs: nothing passed, so not needed.
- Fallback (Mix A legs on other Exness index CFDs): Exness's index list is US500, USTEC, US30, UK100, GER40, FR40, JP225, AUS200, HK50, STOXX50. All were already tested (rounds 5, 36). Nothing left to run there.
- Conclusion: in US downtrends the best choice for this account is to sit in cash. Mix A's 200-day filter is doing its job.

## Run 3 round 61: new test window (Hazza, Dec 5): nothing before 2000 (r3bm.py, r3bn.py)
- Rule from now on: judge bots on 2012-2023 and 2024+. 2000-2011 is only a crash check (worst drop, incl. 2008, must stay under $400), not a profit test. No data before 2000.
- Mix A (daily paper logic, real min lots), 2000-11 | 2012-23 | 2024+: +$195 | +$200 | +$371 per yr, worst drop $236 | $312 | $225, losing years 2 | 1 | 0, win 85-87%. Worst drop since 2000 = $312 (Jul 2020). Minute CFD data: 2012-23 +$158 (drop $255), 2024+ +$433 (drop $155).
  - Legs (2000-11 | 2012-23 | 2024+ per yr): wr10 +24 | +36 | +38; 3-down quick +19 | +10 | +37; 3-down (4 indices) +102 | +105 | +260; TOM +51 | +50 | +37.
- Re-check of things that failed only because of 1990s data:
  - Union rule (3-down OR RSI4 OR %R10, TP 0.3, 8 indices): still FAILS. 2012-23 drop $656 (daily), 2000-11 drop $432.
  - Other old-data fails (weekly dips, pre-holiday, max-hold exits, US/bear dips in round 60) also failed against random or on profit in 2012+, so the new window does not rescue them.

## Run 3 round 62: re-pick the $1k mix on 2012-2023 only (r3bo.py) - Mix A stays
- Pool: 31 passed shadow rules (%R10, 3-down, 3-down quick on 9 indices; TOM, WVF, CVR3), same daily paper logic and min-lot notionals as Mix A (US30/AUS200/HK50/STOXX50 at an assumed $1k). Picked only on 2012-23 profit per drop; 2000-11 used as crash check (drop < $400).
- Results 2000-11 | 2012-23 | 2024+ (per yr, worst drop):
  - Mix A: +195 dd 236 | +200 dd 312 | +371 dd 222
  - Re-pick A (greedy on profit, drop cap 400): +170 dd 398 | +232 dd 396 | +270 dd 254
  - Re-pick B (greedy on profit per drop, 8 legs, mostly Europe): +91 dd 217 | +173 dd 121 | +155 dd 173
- Picking on 2012-23 gives either more 2012-23 profit with a drop at the limit, or a smoother set, but both earn much less than Mix A in 2024+ (unseen for the re-pick). Mix A stays the pick.
- Side note: STOXX50 %R10 and 3-down did well in 2012-23 (+$43 and +$38/yr, drops $56-64) but are flat in 2000-11; Exness STOXX50 min lot unverified. Not added.

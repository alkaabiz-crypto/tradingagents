# US stock CFDs, daily-bar DCA test (Exness Standard, swap-free assumed)

Daily-bar version of the minute DCA engine with worst-case intrabar ordering, run on 15 US stocks, 2012-26.
Data: split-adjusted daily OHLC from Yahoo, checked against the Nasdaq API. No 1-minute stock data was available
(Alpaca returns 401, and the Stooq CSV now sits behind a JavaScript proof-of-work page, so the Nasdaq API was used instead).

## Bottom line
- Only 3 of the 135 paper-rule runs pass (9 rules x 15 stocks): **MSFT Q, META Q and NVDA T**.
- The grid (1,728 settings per stock, about 26,000 runs) gives 63 full passers: **NVDA 52, MSFT 8, V 2, AMD 1**. No other stock passes.
- Walk-forward (pick on 2012-19 only, with all the in-sample checks, then test 2020-26 on all checks):
  - NVDA: 5 of 5 picks pass.
  - MSFT: 4 of 5 pass.
  - AAPL: 1 of 5 passes.
  - V and AMD: 0 of 5 pass. V's picks stay profitable but do not beat the random-day baseline; AMD's fail outright.
  - Every other stock: 0 of 5.
- So only **NVDA** (IBS and IBS<0.1 dip-buying) and **MSFT** (2-signal dip and IBS) survive every check, including the walk-forward.
- The amounts are small. One share at today's price earns about $20-150 a year per bot, so the $300 drop limit only
  really binds on LLY and COST.
- These are daily-bar backtests. They cannot be checked to the 1-minute standard of the US500 bots.

## Daily engine (code: deng.py, dlib.py)
- A basket opens at the close of the decision day. The signal comes from that day's bar, and the 200-day SMA from the stock's own closes.
- After that, each day, for a long basket (mirrored for shorts), the LOW is assumed to come first:
  - Adds fill at entry - k*step*ATR14 (the step grows by stepm), or at the open if the day gaps through the level.
  - The basket stop (stop x ATR, 0 = none) is checked at the low before any TP.
  - Then TP (average + tp x ATR) counts only if the HIGH reaches the TP from the average BEFORE that day's adds.
  - On a day with adds, the smaller of the two possible outcomes is booked: the original lots exit at the original TP
    and the adds never fill. If the low came first and the adds were kept, the TP would pay more, so the engine does
    not count that case.
  - Signal-off exits at the close if close > prior high (long) or close < prior low (short). '5day' exits at the close 5 days after entry.
- Changes from the spec:
  - The stop is measured from the basket AVERAGE, as in eng2.run2, not from the first entry.
  - win='day' (rules U, T, W, Q) cannot re-enter during the day on daily bars, so a basket opens only at the close.
    These rules therefore get roughly half the minute-engine trade count.
- Drop is marked at each daily close at today's prices. That is the pass rule. The drop marked at each daily low is shown too (ddlow).
- Sizing: whole shares, minimum 1 share. Lots are max(1, round(am^j)). Each basket's P&L is scaled by P_last/P_entry (lib.py's scl).

## Engine check on US500 (validate_us500.py, res/validate_us500_tpmode*.csv)
Same histdata US500 daily bars (m_SPXUSD.npz dO/dH/dL/dC, 9:30-15:55 NY), the same signals and the same US500 costs
(0.40 spread, 0.10 slippage, 0.14 lot). The minute-engine figures are from results/portall/portall_SPXUSD.csv, starting 2014.
Format: $ / drop at the daily close / drop at the daily low, then trades and win rate.

| bot | minute_2014_23 | daily_2014_23 | minute_2024 | daily_2024 | full-session bars 2014-23 | full-session bars 2024+ | Yahoo ^GSPC 2014-23 | Yahoo ^GSPC 2024+ | no TP on add day 2014-23 | no TP on add day 2024+ |
|---|---|---|---|---|---|---|---|---|---|---|
| A %R2-80 calm | 1857 dd266 n214 w88% | 1297 dd409/421 n215 w90% | 1055 dd84 n68 w97% | 804 dd96/99 n70 w96% | 366 dd454/470 n223 w87% | 525 dd99/136 n69 w94% | 730 dd537/537 n222 w89% | 753 dd56/64 n65 w97% | 1463 dd409/421 n207 w87% | 758 dd172/181 n63 w90% |
| B %R2-80 calm 5-day | 1021 dd169 n206 w93% | 959 dd218/223 n219 w89% | 504 dd58 n67 w97% | 655 dd59/68 n68 w97% | 631 dd233/238 n226 w90% | 446 dd59/83 n71 w97% | 487 dd314/321 n225 w90% | 497 dd41/63 n65 w97% | 836 dd244/253 n214 w87% | 592 dd132/134 n65 w94% |
| U %R5-90 calm | 164 dd223 n316 w92% | -192 dd243/243 n77 w86% | 341 dd77 n158 w96% | 157 dd38/52 n35 w97% | -167 dd222/224 n82 w89% | 76 dd38/52 n36 w97% | -139 dd237/237 n88 w89% | 189 dd28/37 n30 w100% | -30 dd182/182 n74 w84% | 187 dd52/66 n34 w94% |
| I IBS long | 1460 dd258 n252 w90% | 1076 dd291/296 n254 w89% | 670 dd194 n91 w91% | 712 dd122/149 n96 w94% | 736 dd292/297 n263 w88% | 519 dd145/195 n97 w91% | 411 dd378/381 n260 w85% | 561 dd194/205 n100 w90% | 1302 dd291/296 n244 w87% | 538 dd245/263 n86 w88% |
| T IBS<0.1 all-day | 1092 dd245 n298 w91% | 570 dd219/220 n150 w89% | 942 dd97 n115 w94% | 448 dd65/75 n50 w96% | 219 dd237/238 n153 w89% | 286 dd75/107 n51 w96% | 16 dd326/327 n189 w88% | 375 dd58/60 n57 w95% | 814 dd206/220 n146 w87% | 426 dd79/81 n49 w94% |
| W Turnaround Tue | 1089 dd210 n308 w92% | 673 dd135/140 n167 w90% | 624 dd79 n81 w95% | 345 dd63/75 n50 w92% | 286 dd264/328 n167 w90% | 310 dd70/80 n50 w92% | 322 dd205/206 n153 w89% | 160 dd192/192 n47 w91% | 585 dd145/186 n167 w88% | 353 dd63/75 n50 w92% |
| D 2-signal dip | 1104 dd168 n220 w90% | 898 dd273/273 n214 w89% | 663 dd84 n81 w95% | 758 dd65/75 n80 w98% | 400 dd291/292 n224 w88% | 510 dd75/84 n81 w94% | 314 dd233/233 n228 w89% | 678 dd44/54 n79 w95% | 906 dd232/232 n207 w86% | 738 dd79/95 n73 w95% |
| Q 3-signal quick dip | 402 dd104 n646 w91% | 282 dd66/68 n165 w94% | 196 dd98 n246 w93% | 153 dd26/28 n50 w90% | 91 dd66/70 n178 w96% | 58 dd21/33 n55 w95% | 147 dd88/96 n179 w92% | 156 dd16/21 n50 w96% | 282 dd66/68 n165 w94% | 153 dd26/28 n50 w90% |
| L 5-day low | 952 dd157 n195 w95% | 300 dd253/258 n182 w88% | 343 dd114 n61 w98% | 425 dd38/46 n63 w98% | -24 dd313/317 n194 w90% | 260 dd77/119 n64 w98% | -313 dd489/501 n181 w88% | 329 dd168/177 n64 w98% | 353 dd462/524 n167 w85% | 455 dd77/86 n54 w94% |

- For A, I and D on the same bars:
  - 2014-23 profit is 15-30% lower than the minute engine, and the drop is 1.1-1.6x larger (A 409 vs 266, I 291 vs 258, D 273 vs 168).
  - 2024+ is close: A 804 vs 1055, I 712 vs 670, D 758 vs 663.
  - So the daily engine is more pessimistic overall. It is not strictly more pessimistic in every cell (I and D 2024+ profit is slightly higher).
- Bars that include the overnight CFD session, or Yahoo cash ^GSPC bars, are much more pessimistic still.
- Stock CFDs trade only the cash session, so the 'daily' column is the relevant one.

## Data audit (audit.py, res/audit.csv)
Yahoo v8 chart vs the Nasdaq historical API. Nasdaq serves only the last 10 years, so the overlap starts 2016-11-28.
Pass rules:
- daily close-return correlation > 0.99 at lag 0 and far above lag +-1;
- price levels match within 2%;
- no day where the two sources' returns differ by more than 5%;
- no unadjusted split jump.

| ticker | overlap | overlap_start | corr0 | corr_m1 | max_level_dev | days_ret_diff_gt5pct | split_dates | split_jumps | PASS |
|---|---|---|---|---|---|---|---|---|---|
| AAPL | 2512 | 2016-11-28 | 1.0 | -0.064 | 0.0007 | 0 | 2014-06-09x7;2020-08-31x4 |  | True |
| MSFT | 2512 | 2016-11-28 | 1.0 | -0.127 | 0.0 | 0 |  |  | True |
| NVDA | 2512 | 2016-11-28 | 1.0 | -0.093 | 0.0002 | 0 | 2021-07-20x4;2024-06-10x10 |  | True |
| AMZN | 2512 | 2016-11-28 | 1.0 | -0.016 | 0.0005 | 0 | 2022-06-06x20 |  | True |
| GOOGL | 2512 | 2016-11-28 | 1.0 | -0.049 | 0.0002 | 0 | 2014-04-03x1.998;2022-07-18x20 |  | True |
| META | 2512 | 2016-11-28 | 1.0 | -0.046 | 0.0 | 0 |  |  | True |
| TSLA | 2512 | 2016-11-28 | 1.0 | -0.017 | 0.0 | 0 | 2020-08-31x5;2022-08-25x3 |  | True |
| NFLX | 2512 | 2016-11-28 | 1.0 | -0.017 | 0.0008 | 0 | 2015-07-15x7;2025-11-17x10 |  | True |
| AMD | 2512 | 2016-11-28 | 1.0 | -0.038 | 0.0007 | 0 |  |  | True |
| JPM | 2512 | 2016-11-28 | 1.0 | -0.102 | 0.0 | 0 |  |  | True |
| AVGO | 2512 | 2016-11-28 | 1.0 | -0.057 | 0.0003 | 0 | 2024-07-15x10 |  | True |
| COST | 2512 | 2016-11-28 | 1.0 | -0.031 | 0.0 | 0 |  |  | True |
| LLY | 2512 | 2016-11-28 | 0.9998 | -0.033 | 0.0151 | 0 |  |  | True |
| V | 2512 | 2016-11-28 | 1.0 | -0.118 | 0.0 | 0 | 2015-03-19x4 |  | True |
| XOM | 2512 | 2016-11-28 | 1.0 | -0.02 | 0.0 | 0 |  |  | True |

- All 15 tickers pass.
- Splits before 2016 (AAPL 2014, GOOGL 2014, NFLX 2015, V 2015) can only be checked inside Yahoo: no jump.
- One LLY oddity: on 2019-03-13 the Yahoo close is 1.5% off Nasdaq. That is a single bar, and the correlation is still 0.9998.
- Yahoo's partial bar for today (2026-11-30) is dropped.

## Costs (assumed; the Exness spec page was not reachable)
- Spread 0.05% of price, plus slippage 0.02% per side. The spread is paid once (entry at ask), the same structure as eng2.
- At today's prices, a round trip costs about 0.09%.
- Swap-free status is assumed.
- Contract = 1 share, minimum lot 1, whole shares.
- The '2x costs' check doubles both the spread and the slippage.

## Pass rules (all required)
- 2012-23 and 2024+: profit > 0, drop <= $300 at the daily close, at least 10 trades, win rate >= 60%.
- Beats both the coin-flip-direction baseline and the random-day baseline (8 seeds, mean + 2 sd) in both periods.
- Profitable at 2x costs in both periods.
- At least half of one-step neighbours pass, where a neighbour passes on profit > 0, drop <= 300, win >= 60% and n >= 10 in both periods:
  - rules: step, tp and stop x0.75 / x1.25;
  - grid: the adjacent grid value of step, tp, stop and ne.
- Grid passers also get a walk-forward.

The grid:
- step 0.15/0.25/0.4/0.6, tp 0.2/0.3/0.5, stop 0/1.5/3, ne 1/2, exit sigoff/5day;
- signals ibs, ibs10, rsi2, low5, dip2, turn_tue; calm filter on or off;
- long only, stepm 1.0, equal 1-share lots, adds not trend-gated.

## Paper rules A-L per stock (res/rules_all.csv); 1 = PASS
| ticker | A %R2-80 calm | B %R2-80 calm 5-day | D 2-signal dip | I IBS long | L 5-day low | Q 3-signal quick dip | T IBS<0.1 all-day | U %R5-90 calm | W Turnaround Tue |
|---|---|---|---|---|---|---|---|---|---|
| AAPL | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| AMD | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| AMZN | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| AVGO | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| COST | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| GOOGL | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| JPM | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| LLY | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| META | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 |
| MSFT | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 |
| NFLX | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| NVDA | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 |
| TSLA | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| V | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| XOM | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |

All rule results, as $ / drop, trades and win rate:

| ticker | bot | pre | post | neigh | PASS |
|---|---|---|---|---|---|
| AAPL | A %R2-80 calm | -661/838 n270 w79% | -161/324 n43 w74% | 0/6 | False |
| AAPL | B %R2-80 calm 5-day | -271/552 n277 w81% | -101/168 n44 w75% | 0/6 | False |
| AAPL | U %R5-90 calm | -117/159 n93 w83% | -179/191 n24 w71% | 0/6 | False |
| AAPL | I IBS long | 1020/156 n327 w85% | 73/98 n70 w84% | 4/4 | False |
| AAPL | T IBS<0.1 all-day | 659/115 n203 w87% | 129/57 n36 w89% | 6/6 | False |
| AAPL | W Turnaround Tue | 348/197 n157 w88% | 0/147 n50 w82% | 2/6 | False |
| AAPL | D 2-signal dip | 362/205 n241 w86% | -47/165 n44 w77% | 2/6 | False |
| AAPL | Q 3-signal quick dip | 181/33 n187 w91% | -9/30 n34 w71% | 0/4 | False |
| AAPL | L 5-day low | -247/529 n200 w86% | -55/194 n50 w80% | 0/4 | False |
| MSFT | A %R2-80 calm | 1264/460 n266 w88% | 74/277 n51 w88% | 1/6 | False |
| MSFT | B %R2-80 calm 5-day | 529/260 n273 w87% | 183/146 n50 w90% | 5/6 | False |
| MSFT | U %R5-90 calm | 286/64 n83 w95% | -15/72 n22 w86% | 0/6 | False |
| MSFT | I IBS long | 1749/229 n341 w89% | 382/127 n64 w88% | 4/4 | False |
| MSFT | T IBS<0.1 all-day | 619/285 n203 w86% | 296/55 n40 w88% | 3/6 | False |
| MSFT | W Turnaround Tue | 264/377 n197 w85% | 26/106 n36 w83% | 1/6 | False |
| MSFT | D 2-signal dip | 775/196 n241 w86% | 179/81 n49 w84% | 6/6 | False |
| MSFT | Q 3-signal quick dip | 272/56 n183 w92% | 33/27 n39 w85% | 4/4 | True |
| MSFT | L 5-day low | 631/264 n205 w93% | 173/192 n45 w84% | 4/4 | False |
| NVDA | A %R2-80 calm | 297/281 n267 w86% | 176/113 n62 w90% | 5/6 | False |
| NVDA | B %R2-80 calm 5-day | 411/145 n281 w86% | -54/101 n63 w81% | 1/6 | False |
| NVDA | U %R5-90 calm | 67/46 n97 w91% | 105/28 n36 w94% | 5/6 | False |
| NVDA | I IBS long | 833/156 n331 w88% | 138/219 n90 w87% | 4/4 | False |
| NVDA | T IBS<0.1 all-day | 559/71 n191 w88% | 174/53 n57 w91% | 6/6 | True |
| NVDA | W Turnaround Tue | 68/259 n171 w81% | 18/79 n39 w82% | 4/6 | False |
| NVDA | D 2-signal dip | 369/84 n226 w88% | 152/61 n61 w88% | 6/6 | False |
| NVDA | Q 3-signal quick dip | 154/50 n191 w95% | 70/13 n50 w90% | 4/4 | False |
| NVDA | L 5-day low | 187/121 n230 w92% | 202/42 n60 w97% | 4/4 | False |
| AMZN | A %R2-80 calm | -434/668 n270 w80% | 97/359 n69 w86% | 0/6 | False |
| AMZN | B %R2-80 calm 5-day | -33/258 n275 w82% | 132/173 n69 w90% | 1/6 | False |
| AMZN | U %R5-90 calm | 112/55 n84 w90% | 1/106 n29 w90% | 2/6 | False |
| AMZN | I IBS long | 714/136 n302 w85% | 42/220 n88 w83% | 4/4 | False |
| AMZN | T IBS<0.1 all-day | 199/179 n172 w84% | 246/80 n54 w93% | 6/6 | False |
| AMZN | W Turnaround Tue | 157/197 n176 w85% | 67/73 n51 w86% | 6/6 | False |
| AMZN | D 2-signal dip | 223/270 n223 w82% | 148/155 n71 w87% | 6/6 | False |
| AMZN | Q 3-signal quick dip | 91/66 n167 w88% | 58/53 n60 w90% | 4/4 | False |
| AMZN | L 5-day low | -347/435 n195 w86% | -169/296 n49 w84% | 0/4 | False |
| GOOGL | A %R2-80 calm | -178/646 n260 w81% | 49/155 n45 w78% | 0/6 | False |
| GOOGL | B %R2-80 calm 5-day | 15/256 n260 w81% | 116/61 n44 w89% | 3/6 | False |
| GOOGL | U %R5-90 calm | 63/57 n101 w91% | 8/32 n25 w92% | 4/6 | False |
| GOOGL | I IBS long | 497/207 n315 w85% | -89/170 n76 w76% | 0/4 | False |
| GOOGL | T IBS<0.1 all-day | 71/103 n182 w81% | 92/86 n43 w91% | 6/6 | False |
| GOOGL | W Turnaround Tue | 302/118 n195 w86% | 114/49 n43 w88% | 6/6 | False |
| GOOGL | D 2-signal dip | 277/119 n221 w85% | 141/75 n51 w86% | 6/6 | False |
| GOOGL | Q 3-signal quick dip | 55/38 n196 w86% | 25/14 n41 w88% | 4/4 | False |
| GOOGL | L 5-day low | -73/178 n198 w85% | 128/42 n42 w93% | 0/4 | False |
| META | A %R2-80 calm | 341/768 n228 w86% | -1100/1387 n57 w77% | 0/6 | False |
| META | B %R2-80 calm 5-day | 812/357 n233 w88% | -553/650 n59 w75% | 0/6 | False |
| META | U %R5-90 calm | 204/158 n96 w94% | 93/72 n20 w95% | 6/6 | False |
| META | I IBS long | 2064/341 n304 w86% | 350/377 n81 w85% | 0/4 | False |
| META | T IBS<0.1 all-day | 1508/363 n168 w87% | 345/127 n38 w90% | 1/6 | False |
| META | W Turnaround Tue | 930/410 n168 w88% | 178/295 n40 w82% | 2/6 | False |
| META | D 2-signal dip | 558/326 n220 w84% | 209/238 n48 w85% | 0/6 | False |
| META | Q 3-signal quick dip | 366/67 n170 w91% | 147/23 n41 w98% | 4/4 | True |
| META | L 5-day low | 1179/319 n184 w91% | -309/667 n52 w83% | 0/4 | False |
| TSLA | A %R2-80 calm | -3000/3078 n250 w76% | -755/1037 n63 w76% | 0/6 | False |
| TSLA | B %R2-80 calm 5-day | -737/1018 n263 w78% | -443/511 n63 w79% | 0/6 | False |
| TSLA | U %R5-90 calm | -197/295 n66 w82% | -23/107 n16 w88% | 0/6 | False |
| TSLA | I IBS long | 209/751 n270 w80% | -174/482 n59 w80% | 0/4 | False |
| TSLA | T IBS<0.1 all-day | -140/835 n154 w78% | -119/333 n36 w75% | 0/6 | False |
| TSLA | W Turnaround Tue | 718/514 n144 w83% | -128/467 n26 w81% | 0/6 | False |
| TSLA | D 2-signal dip | -513/640 n167 w81% | -276/440 n44 w73% | 0/6 | False |
| TSLA | Q 3-signal quick dip | 40/212 n133 w84% | 6/159 n36 w81% | 4/4 | False |
| TSLA | L 5-day low | 532/404 n194 w86% | -77/428 n50 w88% | 0/4 | False |
| NFLX | A %R2-80 calm | -348/353 n275 w79% | 115/16 n61 w90% | 0/6 | False |
| NFLX | B %R2-80 calm 5-day | -182/188 n290 w79% | 60/8 n62 w90% | 0/6 | False |
| NFLX | U %R5-90 calm | -31/40 n93 w85% | 9/1 n15 w100% | 0/6 | False |
| NFLX | I IBS long | -36/115 n293 w83% | 55/9 n62 w87% | 0/4 | False |
| NFLX | T IBS<0.1 all-day | -88/137 n170 w82% | 8/11 n31 w81% | 0/6 | False |
| NFLX | W Turnaround Tue | 8/43 n184 w85% | 31/10 n36 w86% | 6/6 | False |
| NFLX | D 2-signal dip | -64/117 n213 w84% | 21/19 n45 w89% | 1/6 | False |
| NFLX | Q 3-signal quick dip | -17/37 n168 w88% | 12/3 n40 w95% | 0/4 | False |
| NFLX | L 5-day low | -162/165 n211 w85% | 30/36 n54 w96% | 0/4 | False |
| AMD | A %R2-80 calm | -940/1274 n286 w80% | 22/551 n49 w82% | 0/6 | False |
| AMD | B %R2-80 calm 5-day | 249/734 n294 w82% | 131/317 n50 w80% | 0/6 | False |
| AMD | U %R5-90 calm | -228/357 n86 w86% | -23/126 n13 w92% | 0/6 | False |
| AMD | I IBS long | 647/791 n278 w82% | 469/323 n66 w83% | 0/4 | False |
| AMD | T IBS<0.1 all-day | 811/441 n173 w82% | 123/170 n35 w80% | 0/6 | False |
| AMD | W Turnaround Tue | 1269/293 n140 w87% | 106/369 n46 w80% | 0/6 | False |
| AMD | D 2-signal dip | 825/426 n208 w82% | 174/232 n36 w83% | 0/6 | False |
| AMD | Q 3-signal quick dip | 103/130 n173 w84% | -36/102 n25 w76% | 0/4 | False |
| AMD | L 5-day low | -1002/1124 n206 w85% | 664/214 n61 w95% | 0/4 | False |
| JPM | A %R2-80 calm | -366/564 n279 w84% | 64/153 n62 w84% | 0/6 | False |
| JPM | B %R2-80 calm 5-day | -167/418 n285 w82% | 140/41 n62 w87% | 0/6 | False |
| JPM | U %R5-90 calm | -22/153 n104 w88% | 49/24 n22 w96% | 1/6 | False |
| JPM | I IBS long | 220/193 n306 w83% | 342/86 n102 w89% | 4/4 | False |
| JPM | T IBS<0.1 all-day | -23/398 n169 w82% | 157/67 n64 w88% | 0/6 | False |
| JPM | W Turnaround Tue | 190/137 n189 w84% | -48/121 n57 w82% | 1/6 | False |
| JPM | D 2-signal dip | 33/282 n255 w85% | 161/87 n62 w86% | 5/6 | False |
| JPM | Q 3-signal quick dip | -3/75 n201 w87% | 57/13 n48 w96% | 2/4 | False |
| JPM | L 5-day low | -76/275 n210 w87% | 23/74 n46 w89% | 1/4 | False |
| AVGO | A %R2-80 calm | -748/1154 n268 w80% | 268/226 n46 w85% | 0/6 | False |
| AVGO | B %R2-80 calm 5-day | -267/529 n280 w81% | 198/146 n50 w84% | 0/6 | False |
| AVGO | U %R5-90 calm | -53/147 n104 w88% | 44/61 n18 w89% | 0/6 | False |
| AVGO | I IBS long | 782/322 n334 w84% | 336/132 n82 w82% | 1/4 | False |
| AVGO | T IBS<0.1 all-day | 81/237 n198 w82% | 384/116 n55 w86% | 5/6 | False |
| AVGO | W Turnaround Tue | 286/182 n190 w86% | 105/133 n51 w80% | 5/6 | False |
| AVGO | D 2-signal dip | 53/455 n239 w82% | 120/108 n38 w84% | 0/6 | False |
| AVGO | Q 3-signal quick dip | 70/85 n183 w84% | 53/33 n29 w83% | 4/4 | False |
| AVGO | L 5-day low | -195/350 n198 w86% | 141/128 n47 w87% | 0/4 | False |
| COST | A %R2-80 calm | -849/1469 n258 w82% | -550/812 n62 w76% | 0/6 | False |
| COST | B %R2-80 calm 5-day | -815/956 n262 w83% | -41/294 n64 w78% | 0/6 | False |
| COST | U %R5-90 calm | -181/307 n92 w88% | -15/117 n17 w88% | 0/6 | False |
| COST | I IBS long | -65/660 n288 w84% | -37/438 n68 w76% | 0/4 | False |
| COST | T IBS<0.1 all-day | -225/637 n178 w82% | 124/194 n45 w76% | 0/6 | False |
| COST | W Turnaround Tue | -111/492 n190 w80% | 141/194 n39 w80% | 0/6 | False |
| COST | D 2-signal dip | -182/738 n225 w85% | 147/127 n40 w78% | 0/6 | False |
| COST | Q 3-signal quick dip | -126/215 n171 w86% | 95/48 n39 w87% | 1/4 | False |
| COST | L 5-day low | -1029/1075 n201 w88% | -345/495 n49 w86% | 0/4 | False |
| LLY | A %R2-80 calm | -3000/3527 n204 w82% | -403/1541 n55 w78% | 0/6 | False |
| LLY | B %R2-80 calm 5-day | -1466/2117 n239 w79% | 171/621 n58 w79% | 0/6 | False |
| LLY | U %R5-90 calm | 72/353 n95 w90% | 5/419 n17 w88% | 0/6 | False |
| LLY | I IBS long | 1599/904 n324 w84% | 937/427 n67 w81% | 0/4 | False |
| LLY | T IBS<0.1 all-day | -1120/1902 n202 w77% | 708/434 n43 w81% | 0/6 | False |
| LLY | W Turnaround Tue | 311/770 n213 w82% | 135/361 n40 w75% | 0/6 | False |
| LLY | D 2-signal dip | -359/1234 n207 w82% | 646/273 n45 w78% | 0/6 | False |
| LLY | Q 3-signal quick dip | -138/516 n178 w86% | 209/79 n39 w90% | 0/4 | False |
| LLY | L 5-day low | 1073/904 n217 w88% | -1293/1592 n51 w78% | 0/4 | False |
| V | A %R2-80 calm | 667/243 n281 w89% | -328/474 n42 w79% | 0/6 | False |
| V | B %R2-80 calm 5-day | 291/259 n274 w88% | -102/223 n45 w82% | 0/6 | False |
| V | U %R5-90 calm | 114/67 n98 w94% | 26/36 n21 w95% | 6/6 | False |
| V | I IBS long | 1516/210 n392 w90% | 38/127 n68 w82% | 4/4 | False |
| V | T IBS<0.1 all-day | 361/165 n239 w87% | 78/86 n39 w90% | 6/6 | False |
| V | W Turnaround Tue | 476/249 n231 w88% | 66/109 n40 w85% | 5/6 | False |
| V | D 2-signal dip | 708/124 n301 w89% | -2/129 n43 w86% | 4/6 | False |
| V | Q 3-signal quick dip | 206/68 n224 w93% | -23/36 n28 w86% | 0/4 | False |
| V | L 5-day low | 353/169 n192 w93% | 105/54 n44 w96% | 4/4 | False |
| XOM | A %R2-80 calm | -151/307 n272 w86% | -82/120 n60 w82% | 0/6 | False |
| XOM | B %R2-80 calm 5-day | 45/116 n280 w85% | -32/70 n59 w83% | 0/6 | False |
| XOM | U %R5-90 calm | -77/79 n71 w83% | -3/19 n24 w92% | 0/6 | False |
| XOM | I IBS long | 215/73 n221 w87% | 33/76 n71 w82% | 3/4 | False |
| XOM | T IBS<0.1 all-day | 39/81 n134 w87% | -16/49 n40 w80% | 1/6 | False |
| XOM | W Turnaround Tue | -119/168 n128 w81% | 49/36 n40 w88% | 0/6 | False |
| XOM | D 2-signal dip | -139/174 n172 w84% | 15/39 n50 w84% | 0/6 | False |
| XOM | Q 3-signal quick dip | 34/17 n148 w90% | -18/29 n34 w85% | 0/4 | False |
| XOM | L 5-day low | -132/182 n182 w85% | -8/55 n57 w91% | 0/4 | False |

## Every passer, full settings (res/passers.csv)
- Rule cfg = (dirm, win, step, stepm, ne, am, tp, stop, exit, addm).
- Grid passers are all long-only, 'once', stepm 1.0, am 1.0, addm 0.
- Columns ending _dd are the drop at the daily close; _ddlow is the drop at the daily low.
- The last two columns show where the passer ranked among 2012-19 candidates, and its own 2020-26 $ / drop.
- A blank rank means it is a paper rule (no selection).

| ticker | setting | pre_pnl | pre_dd | pre_ddlow | pre_n | pre_win | post_pnl | post_dd | post_ddlow | post_n | post_win | pre_2xcost | post_2xcost | neigh | rank_2012_19 | out_2020_26 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| MSFT | Q 3-signal quick dip dip3 calm ('long', 'day', 0.15, 1.5, 0, 1.0, 0.15, 0.0, 'sigoff', 1) | 272 | 56 | 65 | 183 | 92 | 33 | 27 | 30 | 39 | 85 | 197 | 23 | 4/4 |  |  |
| NVDA | T IBS<0.1 all-day ibs10 none ('long', 'day', 0.4, 1.0, 1, 2.0, 0.5, 3.0, '5day', 0) | 559 | 71 | 83 | 191 | 88 | 174 | 53 | 60 | 57 | 91 | 436 | 167 | 6/6 |  |  |
| META | Q 3-signal quick dip dip3 calm ('long', 'day', 0.15, 1.5, 0, 1.0, 0.15, 0.0, 'sigoff', 1) | 366 | 67 | 85 | 170 | 91 | 147 | 23 | 33 | 41 | 98 | 365 | 118 | 4/4 |  |  |
| MSFT | grid ibs calm step0.15 tp0.5 stop0.0 ne1 sigoff | 803 | 189 | 205 | 234 | 85 | 138 | 88 | 94 | 47 | 85 | 693 | 118 | 4/4 | 212.0 | 536/88 n129 w88% |
| MSFT | grid ibs calm step0.15 tp0.5 stop1.5 ne2 sigoff | 585 | 234 | 242 | 255 | 85 | 198 | 76 | 82 | 51 | 84 | 217 | 174 | 3/5 | 579.0 | 568/79 n141 w86% |
| MSFT | grid ibs calm step0.25 tp0.5 stop0.0 ne1 sigoff | 818 | 174 | 190 | 236 | 86 | 147 | 86 | 93 | 47 | 85 | 682 | 127 | 5/5 | 205.0 | 557/86 n130 w88% |
| MSFT | grid ibs calm step0.25 tp0.5 stop1.5 ne1 sigoff | 489 | 222 | 227 | 257 | 83 | 153 | 51 | 57 | 51 | 82 | 307 | 136 | 5/6 | 801.0 | 486/51 n142 w85% |
| MSFT | grid ibs calm step0.25 tp0.5 stop1.5 ne1 5day | 458 | 219 | 225 | 260 | 83 | 180 | 50 | 54 | 51 | 86 | 267 | 164 | 6/6 | 773.0 | 476/50 n144 w86% |
| MSFT | grid ibs calm step0.25 tp0.5 stop1.5 ne2 sigoff | 669 | 213 | 222 | 255 | 86 | 245 | 68 | 77 | 51 | 88 | 364 | 165 | 5/6 | 505.0 | 676/72 n140 w89% |
| MSFT | grid ibs none step0.6 tp0.5 stop1.5 ne2 sigoff | 1093 | 150 | 150 | 367 | 90 | 273 | 82 | 83 | 65 | 88 | 920 | 241 | 5/5 | 97.0 | 820/138 n197 w90% |
| MSFT | grid dip2 none step0.25 tp0.2 stop3.0 ne2 sigoff | 1075 | 212 | 249 | 410 | 93 | 180 | 68 | 78 | 75 | 92 | 823 | 132 | 5/5 | 65.0 | 654/113 n218 w93% |
| NVDA | grid ibs10 none step0.15 tp0.3 stop3.0 ne1 sigoff | 291 | 44 | 47 | 198 | 90 | 104 | 25 | 30 | 55 | 89 | 243 | 97 | 5/5 | 760.0 | 333/44 n136 w93% |
| NVDA | grid ibs10 none step0.15 tp0.3 stop3.0 ne2 sigoff | 391 | 68 | 73 | 199 | 92 | 133 | 38 | 44 | 55 | 93 | 379 | 124 | 5/5 | 564.0 | 438/68 n137 w95% |
| NVDA | grid ibs10 none step0.15 tp0.5 stop0.0 ne1 sigoff | 422 | 79 | 81 | 177 | 85 | 145 | 34 | 36 | 55 | 87 | 351 | 139 | 4/4 | 329.0 | 443/79 n126 w88% |
| NVDA | grid ibs10 none step0.15 tp0.5 stop0.0 ne2 5day | 598 | 76 | 88 | 189 | 88 | 142 | 58 | 64 | 56 | 89 | 401 | 135 | 4/4 | 356.0 | 621/76 n132 w91% |
| NVDA | grid ibs10 none step0.15 tp0.5 stop3.0 ne1 sigoff | 387 | 83 | 83 | 181 | 85 | 146 | 23 | 30 | 55 | 87 | 317 | 140 | 4/4 | 388.0 | 420/83 n126 w88% |
| NVDA | grid ibs10 none step0.15 tp0.5 stop3.0 ne1 5day | 439 | 50 | 61 | 188 | 86 | 127 | 36 | 40 | 56 | 89 | 344 | 121 | 4/4 | 290.0 | 429/50 n130 w88% |
| NVDA | grid ibs10 none step0.15 tp0.5 stop3.0 ne2 sigoff | 506 | 129 | 129 | 184 | 87 | 178 | 36 | 44 | 55 | 91 | 410 | 170 | 4/4 | 232.0 | 533/129 n129 w91% |
| NVDA | grid ibs10 none step0.15 tp0.5 stop3.0 ne2 5day | 640 | 76 | 88 | 191 | 88 | 142 | 58 | 64 | 56 | 89 | 449 | 135 | 4/4 | 203.0 | 621/76 n132 w91% |
| NVDA | grid ibs10 none step0.25 tp0.2 stop3.0 ne2 sigoff | 338 | 67 | 73 | 201 | 96 | 109 | 36 | 42 | 56 | 95 | 306 | 95 | 5/5 | 507.0 | 356/67 n141 w96% |
| NVDA | grid ibs10 none step0.25 tp0.3 stop3.0 ne1 sigoff | 321 | 45 | 47 | 199 | 92 | 108 | 24 | 29 | 55 | 89 | 290 | 101 | 6/6 | 609.0 | 349/45 n137 w93% |
| NVDA | grid ibs10 none step0.25 tp0.5 stop0.0 ne1 sigoff | 374 | 78 | 80 | 176 | 85 | 149 | 33 | 35 | 55 | 87 | 332 | 143 | 5/5 | 457.0 | 422/78 n126 w88% |
| NVDA | grid ibs10 none step0.25 tp0.5 stop0.0 ne2 sigoff | 516 | 116 | 119 | 178 | 86 | 199 | 48 | 51 | 55 | 93 | 458 | 191 | 5/5 | 280.0 | 574/116 n128 w92% |
| NVDA | grid ibs10 none step0.25 tp0.5 stop0.0 ne2 5day | 553 | 72 | 84 | 188 | 88 | 172 | 54 | 61 | 57 | 91 | 456 | 165 | 5/5 | 467.0 | 627/72 n132 w92% |
| NVDA | grid ibs10 none step0.25 tp0.5 stop3.0 ne1 sigoff | 347 | 83 | 83 | 180 | 86 | 149 | 23 | 29 | 55 | 87 | 307 | 144 | 5/5 | 462.0 | 397/83 n126 w88% |
| NVDA | grid ibs10 none step0.25 tp0.5 stop3.0 ne1 5day | 391 | 50 | 61 | 188 | 86 | 130 | 35 | 39 | 56 | 89 | 324 | 124 | 5/5 | 375.0 | 406/50 n130 w88% |
| NVDA | grid ibs10 none step0.25 tp0.5 stop3.0 ne2 sigoff | 449 | 142 | 142 | 182 | 87 | 198 | 34 | 42 | 55 | 93 | 393 | 191 | 5/5 | 300.0 | 515/142 n128 w92% |
| NVDA | grid ibs10 none step0.25 tp0.5 stop3.0 ne2 5day | 592 | 72 | 84 | 190 | 88 | 172 | 54 | 61 | 57 | 91 | 499 | 165 | 5/5 | 291.0 | 627/72 n132 w92% |
| NVDA | grid ibs10 none step0.4 tp0.3 stop3.0 ne1 sigoff | 332 | 45 | 46 | 198 | 92 | 118 | 22 | 28 | 55 | 89 | 318 | 112 | 6/6 | 612.0 | 371/45 n137 w93% |
| NVDA | grid ibs10 none step0.4 tp0.3 stop3.0 ne2 sigoff | 393 | 67 | 68 | 199 | 94 | 160 | 31 | 37 | 55 | 94 | 380 | 147 | 6/6 | 509.0 | 461/67 n137 w96% |
| NVDA | grid ibs10 none step0.4 tp0.5 stop0.0 ne1 sigoff | 369 | 76 | 78 | 176 | 85 | 158 | 31 | 32 | 55 | 89 | 329 | 152 | 5/5 | 442.0 | 422/76 n126 w89% |
| NVDA | grid ibs10 none step0.4 tp0.5 stop0.0 ne1 5day | 378 | 47 | 59 | 186 | 86 | 138 | 33 | 37 | 56 | 89 | 308 | 132 | 5/5 | 545.0 | 429/47 n130 w88% |
| NVDA | grid ibs10 none step0.4 tp0.5 stop0.0 ne2 sigoff | 498 | 109 | 112 | 178 | 89 | 228 | 44 | 46 | 55 | 94 | 445 | 215 | 5/5 | 259.0 | 580/109 n128 w94% |
| NVDA | grid ibs10 none step0.4 tp0.5 stop0.0 ne2 5day | 550 | 65 | 77 | 188 | 89 | 195 | 48 | 54 | 57 | 91 | 491 | 186 | 5/5 | 289.0 | 607/65 n132 w92% |
| NVDA | grid ibs10 none step0.4 tp0.5 stop3.0 ne1 sigoff | 328 | 92 | 92 | 180 | 86 | 158 | 21 | 28 | 55 | 89 | 299 | 153 | 5/5 | 448.0 | 385/92 n126 w89% |
| NVDA | grid ibs10 none step0.4 tp0.5 stop3.0 ne1 5day | 405 | 47 | 59 | 188 | 86 | 138 | 33 | 37 | 56 | 89 | 339 | 132 | 5/5 | 384.0 | 429/47 n130 w88% |
| NVDA | grid ibs10 none step0.4 tp0.5 stop3.0 ne2 sigoff | 435 | 139 | 139 | 182 | 90 | 227 | 30 | 37 | 55 | 94 | 366 | 214 | 5/5 | 256.0 | 514/139 n128 w94% |
| NVDA | grid ibs10 none step0.4 tp0.5 stop3.0 ne2 5day | 567 | 65 | 77 | 190 | 89 | 195 | 48 | 54 | 57 | 91 | 506 | 186 | 5/5 | 227.0 | 607/65 n132 w92% |
| NVDA | grid ibs10 none step0.6 tp0.2 stop3.0 ne1 sigoff | 271 | 45 | 46 | 201 | 95 | 116 | 22 | 24 | 57 | 96 | 244 | 98 | 4/4 | 781.0 | 329/45 n142 w97% |
| NVDA | grid ibs10 none step0.6 tp0.3 stop3.0 ne1 sigoff | 330 | 45 | 45 | 199 | 93 | 125 | 22 | 27 | 55 | 89 | 298 | 121 | 5/5 | 655.0 | 381/45 n137 w93% |
| NVDA | grid ibs10 none step0.6 tp0.3 stop3.0 ne1 5day | 336 | 45 | 45 | 202 | 94 | 107 | 34 | 38 | 57 | 91 | 296 | 103 | 5/5 | 615.0 | 364/45 n139 w94% |
| NVDA | grid ibs10 none step0.6 tp0.5 stop0.0 ne1 sigoff | 396 | 73 | 75 | 176 | 86 | 170 | 29 | 31 | 55 | 89 | 348 | 163 | 4/4 | 394.0 | 454/73 n127 w91% |
| NVDA | grid ibs10 none step0.6 tp0.5 stop0.0 ne1 5day | 424 | 48 | 57 | 186 | 88 | 158 | 31 | 35 | 57 | 91 | 366 | 152 | 4/4 | 530.0 | 492/44 n131 w92% |
| NVDA | grid ibs10 none step0.6 tp0.5 stop0.0 ne2 sigoff | 457 | 96 | 99 | 177 | 90 | 231 | 40 | 43 | 55 | 96 | 402 | 223 | 4/4 | 217.0 | 529/96 n127 w94% |
| NVDA | grid ibs10 none step0.6 tp0.5 stop0.0 ne2 5day | 495 | 57 | 70 | 187 | 91 | 195 | 40 | 46 | 57 | 91 | 442 | 188 | 4/4 | 263.0 | 544/50 n131 w92% |
| NVDA | grid ibs10 none step0.6 tp0.5 stop1.5 ne1 sigoff | 308 | 53 | 56 | 188 | 85 | 81 | 33 | 34 | 57 | 82 | 193 | 75 | 5/5 | 820.0 | 335/39 n132 w86% |
| NVDA | grid ibs10 none step0.6 tp0.5 stop1.5 ne1 5day | 410 | 41 | 56 | 190 | 86 | 105 | 33 | 33 | 58 | 86 | 271 | 99 | 5/5 | 369.0 | 399/39 n133 w88% |
| NVDA | grid ibs10 none step0.6 tp0.5 stop1.5 ne2 sigoff | 418 | 53 | 68 | 187 | 90 | 109 | 49 | 53 | 56 | 89 | 319 | 103 | 5/5 | 376.0 | 412/49 n130 w91% |
| NVDA | grid ibs10 none step0.6 tp0.5 stop1.5 ne2 5day | 515 | 47 | 68 | 190 | 90 | 119 | 33 | 33 | 57 | 88 | 429 | 113 | 5/5 | 164.0 | 456/47 n131 w91% |
| NVDA | grid ibs10 none step0.6 tp0.5 stop3.0 ne1 sigoff | 350 | 91 | 91 | 180 | 87 | 169 | 21 | 27 | 55 | 89 | 304 | 163 | 4/4 | 419.0 | 412/91 n127 w91% |
| NVDA | grid ibs10 none step0.6 tp0.5 stop3.0 ne1 5day | 448 | 44 | 57 | 188 | 88 | 158 | 31 | 35 | 57 | 91 | 391 | 152 | 4/4 | 380.0 | 492/44 n131 w92% |
| NVDA | grid ibs10 none step0.6 tp0.5 stop3.0 ne2 sigoff | 370 | 130 | 130 | 180 | 91 | 218 | 38 | 38 | 55 | 96 | 316 | 211 | 4/4 | 267.0 | 445/130 n127 w94% |
| NVDA | grid ibs10 none step0.6 tp0.5 stop3.0 ne2 5day | 496 | 50 | 70 | 188 | 91 | 195 | 40 | 46 | 57 | 91 | 444 | 188 | 4/4 | 257.0 | 544/50 n131 w92% |
| NVDA | grid low5 none step0.6 tp0.3 stop1.5 ne1 5day | 69 | 36 | 46 | 169 | 89 | 166 | 17 | 21 | 54 | 94 | 38 | 157 | 6/6 | 1117.0 | 210/36 n115 w92% |
| NVDA | grid dip2 none step0.15 tp0.5 stop3.0 ne1 sigoff | 538 | 63 | 66 | 311 | 86 | 206 | 42 | 44 | 95 | 85 | 456 | 210 | 4/4 | 174.0 | 563/63 n201 w87% |
| NVDA | grid dip2 none step0.15 tp0.5 stop3.0 ne2 sigoff | 680 | 104 | 109 | 313 | 87 | 271 | 63 | 63 | 96 | 88 | 567 | 284 | 4/4 | 99.0 | 732/104 n205 w88% |
| NVDA | grid dip2 none step0.25 tp0.5 stop3.0 ne1 sigoff | 533 | 68 | 71 | 309 | 86 | 207 | 41 | 44 | 95 | 85 | 461 | 213 | 5/5 | 168.0 | 557/68 n201 w87% |
| NVDA | grid dip2 none step0.25 tp0.5 stop3.0 ne2 sigoff | 677 | 108 | 113 | 310 | 87 | 293 | 60 | 60 | 97 | 89 | 600 | 298 | 5/5 | 106.0 | 755/108 n204 w90% |
| NVDA | grid dip2 none step0.4 tp0.5 stop3.0 ne1 sigoff | 526 | 67 | 70 | 309 | 87 | 218 | 40 | 44 | 96 | 86 | 436 | 224 | 5/5 | 171.0 | 562/67 n203 w88% |
| NVDA | grid dip2 none step0.4 tp0.5 stop3.0 ne2 sigoff | 687 | 101 | 106 | 315 | 90 | 337 | 61 | 61 | 97 | 91 | 559 | 349 | 5/5 | 69.0 | 781/101 n206 w92% |
| NVDA | grid dip2 none step0.6 tp0.3 stop3.0 ne2 sigoff | 487 | 88 | 90 | 373 | 94 | 254 | 72 | 72 | 102 | 92 | 422 | 242 | 5/5 | 331.0 | 611/77 n234 w94% |
| NVDA | grid dip2 none step0.6 tp0.5 stop3.0 ne1 sigoff | 534 | 66 | 69 | 308 | 88 | 232 | 40 | 44 | 97 | 87 | 451 | 232 | 4/4 | 163.0 | 579/66 n204 w90% |
| NVDA | grid dip2 none step0.6 tp0.5 stop3.0 ne2 sigoff | 597 | 123 | 128 | 314 | 91 | 335 | 70 | 70 | 97 | 92 | 489 | 336 | 4/4 | 84.0 | 698/123 n205 w93% |
| AMD | grid rsi2 none step0.6 tp0.3 stop0.0 ne2 sigoff | 651 | 278 | 293 | 112 | 96 | 391 | 103 | 117 | 35 | 100 | 556 | 383 | 4/5 | 356.0 | 884/103 n82 w100% |
| V | grid dip2 none step0.6 tp0.3 stop1.5 ne2 sigoff | 349 | 157 | 158 | 446 | 92 | 153 | 49 | 62 | 78 | 94 | 163 | 69 | 6/6 | 278.0 | 35/157 n205 w89% |
| V | grid dip2 none step0.6 tp0.5 stop1.5 ne1 5day | 573 | 108 | 108 | 415 | 85 | 154 | 61 | 72 | 75 | 87 | 275 | 73 | 5/5 | 155.0 | 179/111 n198 w83% |

## Yearly $ (calendar-year windows), every passer
| ticker | setting | 12 | 13 | 14 | 15 | 16 | 17 | 18 | 19 | 20 | 21 | 22 | 23 | 24 | 25 | 26 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| MSFT | Q 3-signal quick dip dip3 calm ('long', 'day', 0.15, 1.5, 0, 1.0, 0.15, 0.0, 'sigoff', 1) | 26 | 43 | 23 | -10 | 12 | 20 | 11 | 39 | 24 | 49 | 0 | 31 | 20 | 10 | 9 |
| NVDA | T IBS<0.1 all-day ibs10 none ('long', 'day', 0.4, 1.0, 1, 2.0, 0.5, 3.0, '5day', 0) | -37 | 36 | 9 | 47 | 28 | 9 | 8 | 39 | 131 | 111 | -67 | 246 | 95 | 64 | 13 |
| META | Q 3-signal quick dip dip3 calm ('long', 'day', 0.15, 1.5, 0, 1.0, 0.15, 0.0, 'sigoff', 1) | 0 | 42 | 60 | 59 | 72 | 20 | 9 | 16 | 15 | -33 | 0 | 95 | 90 | 50 | 3 |
| MSFT | grid ibs calm step0.15 tp0.5 stop0.0 ne1 sigoff | 6 | 58 | 1 | -11 | 93 | 104 | -29 | 176 | 64 | 122 | 0 | 236 | 31 | 96 | 22 |
| MSFT | grid ibs calm step0.15 tp0.5 stop1.5 ne2 sigoff | -10 | -32 | -3 | -45 | 36 | 128 | -80 | 232 | 76 | -8 | 0 | 332 | -12 | 202 | 35 |
| MSFT | grid ibs calm step0.25 tp0.5 stop0.0 ne1 sigoff | 9 | 58 | 12 | -9 | 84 | 107 | -31 | 170 | 77 | 118 | 0 | 239 | 34 | 99 | 23 |
| MSFT | grid ibs calm step0.25 tp0.5 stop1.5 ne1 sigoff | -35 | -17 | -32 | -18 | 37 | 104 | -43 | 165 | 63 | 33 | 0 | 256 | 6 | 144 | 22 |
| MSFT | grid ibs calm step0.25 tp0.5 stop1.5 ne1 5day | -36 | -17 | -35 | -12 | 72 | 102 | -35 | 137 | 66 | 31 | 0 | 219 | 8 | 156 | 34 |
| MSFT | grid ibs calm step0.25 tp0.5 stop1.5 ne2 sigoff | -29 | -45 | -10 | -6 | 96 | 123 | -84 | 203 | 61 | 72 | 0 | 330 | 44 | 203 | 26 |
| MSFT | grid ibs none step0.6 tp0.5 stop1.5 ne2 sigoff | -9 | 16 | 14 | 65 | 166 | 122 | 50 | 152 | 267 | 152 | -45 | 254 | 77 | 108 | 116 |
| MSFT | grid dip2 none step0.25 tp0.2 stop3.0 ne2 sigoff | -9 | 33 | 74 | -118 | 152 | 73 | 175 | 184 | 199 | 89 | -66 | 251 | 60 | 7 | 124 |
| NVDA | grid ibs10 none step0.15 tp0.3 stop3.0 ne1 sigoff | -13 | 20 | 17 | 8 | 8 | 7 | 7 | 17 | 64 | 47 | -23 | 136 | 58 | 36 | 7 |
| NVDA | grid ibs10 none step0.15 tp0.3 stop3.0 ne2 sigoff | -20 | 24 | 19 | 9 | 27 | 0 | -1 | 27 | 82 | 56 | -33 | 195 | 75 | 39 | 16 |
| NVDA | grid ibs10 none step0.15 tp0.5 stop0.0 ne1 sigoff | -25 | 25 | 10 | 32 | 23 | 20 | 17 | 22 | 107 | 70 | -65 | 177 | 78 | 45 | 19 |
| NVDA | grid ibs10 none step0.15 tp0.5 stop0.0 ne2 5day | -36 | 35 | 4 | 46 | 27 | 15 | 8 | 45 | 158 | 101 | -72 | 282 | 91 | 46 | 2 |
| NVDA | grid ibs10 none step0.15 tp0.5 stop3.0 ne1 sigoff | -36 | 25 | 10 | 33 | 23 | 30 | 16 | 22 | 97 | 70 | -79 | 177 | 78 | 45 | 20 |
| NVDA | grid ibs10 none step0.15 tp0.5 stop3.0 ne1 5day | -25 | 24 | 8 | 34 | 15 | 39 | 18 | 30 | 119 | 48 | -46 | 173 | 75 | 40 | 9 |
| NVDA | grid ibs10 none step0.15 tp0.5 stop3.0 ne2 sigoff | -54 | 33 | 11 | 46 | 40 | 30 | 8 | 33 | 108 | 96 | -125 | 267 | 96 | 55 | 25 |
| NVDA | grid ibs10 none step0.15 tp0.5 stop3.0 ne2 5day | -39 | 35 | 4 | 46 | 27 | 41 | 9 | 45 | 158 | 101 | -72 | 282 | 91 | 46 | 2 |
| NVDA | grid ibs10 none step0.25 tp0.2 stop3.0 ne2 sigoff | 8 | 17 | 10 | -5 | 21 | -9 | 23 | 21 | 69 | 52 | -46 | 172 | 64 | 33 | 8 |
| NVDA | grid ibs10 none step0.25 tp0.3 stop3.0 ne1 sigoff | -13 | 21 | 18 | 9 | 9 | 9 | 8 | 17 | 72 | 49 | -19 | 137 | 59 | 36 | 10 |
| NVDA | grid ibs10 none step0.25 tp0.5 stop0.0 ne1 sigoff | -25 | 25 | 12 | 32 | 24 | -6 | 14 | 22 | 105 | 70 | -64 | 158 | 78 | 46 | 22 |
| NVDA | grid ibs10 none step0.25 tp0.5 stop0.0 ne2 sigoff | -35 | 34 | 16 | 41 | 47 | -14 | 13 | 31 | 122 | 92 | -97 | 253 | 100 | 64 | 32 |
| NVDA | grid ibs10 none step0.25 tp0.5 stop0.0 ne2 5day | -34 | 37 | 7 | 43 | 32 | -12 | 7 | 43 | 154 | 97 | -68 | 266 | 95 | 64 | 11 |
| NVDA | grid ibs10 none step0.25 tp0.5 stop3.0 ne1 sigoff | -35 | 25 | 12 | 33 | 24 | 4 | 13 | 22 | 94 | 70 | -79 | 158 | 78 | 46 | 22 |
| NVDA | grid ibs10 none step0.25 tp0.5 stop3.0 ne1 5day | -24 | 25 | 9 | 34 | 16 | 13 | 14 | 34 | 116 | 48 | -45 | 153 | 76 | 41 | 10 |
| NVDA | grid ibs10 none step0.25 tp0.5 stop3.0 ne2 sigoff | -52 | 34 | 16 | 43 | 47 | -1 | 7 | 31 | 104 | 92 | -138 | 253 | 100 | 64 | 32 |
| NVDA | grid ibs10 none step0.25 tp0.5 stop3.0 ne2 5day | -37 | 37 | 7 | 43 | 32 | 12 | 8 | 43 | 154 | 97 | -68 | 266 | 95 | 64 | 11 |
| NVDA | grid ibs10 none step0.4 tp0.3 stop3.0 ne1 sigoff | -13 | 20 | 20 | 10 | 12 | 6 | 9 | 13 | 77 | 52 | -19 | 139 | 63 | 36 | 16 |
| NVDA | grid ibs10 none step0.4 tp0.3 stop3.0 ne2 sigoff | -16 | 21 | 27 | 1 | 31 | 1 | 4 | 14 | 81 | 53 | -33 | 197 | 82 | 40 | 35 |
| NVDA | grid ibs10 none step0.4 tp0.5 stop0.0 ne1 sigoff | -24 | 26 | 15 | 34 | 27 | -9 | 16 | 18 | 86 | 74 | -62 | 162 | 80 | 47 | 28 |
| NVDA | grid ibs10 none step0.4 tp0.5 stop0.0 ne1 5day | -22 | 25 | 11 | 36 | 18 | -6 | 14 | 29 | 96 | 77 | -43 | 156 | 78 | 42 | 16 |
| NVDA | grid ibs10 none step0.4 tp0.5 stop0.0 ne2 sigoff | -31 | 41 | 20 | 29 | 50 | -13 | 18 | 19 | 96 | 87 | -90 | 253 | 107 | 64 | 55 |
| NVDA | grid ibs10 none step0.4 tp0.5 stop0.0 ne2 5day | -30 | 40 | 10 | 32 | 32 | -11 | 15 | 30 | 111 | 92 | -61 | 265 | 102 | 64 | 26 |
| NVDA | grid ibs10 none step0.4 tp0.5 stop3.0 ne1 sigoff | -34 | 26 | 15 | 34 | 27 | 0 | 14 | 18 | 74 | 74 | -88 | 162 | 80 | 47 | 28 |
| NVDA | grid ibs10 none step0.4 tp0.5 stop3.0 ne1 5day | -23 | 25 | 11 | 35 | 18 | 10 | 15 | 29 | 96 | 77 | -43 | 156 | 78 | 42 | 16 |
| NVDA | grid ibs10 none step0.4 tp0.5 stop3.0 ne2 sigoff | -31 | 41 | 20 | 26 | 50 | -2 | 11 | 19 | 77 | 87 | -135 | 253 | 107 | 64 | 53 |
| NVDA | grid ibs10 none step0.4 tp0.5 stop3.0 ne2 5day | -30 | 40 | 10 | 27 | 32 | 11 | 14 | 30 | 111 | 92 | -61 | 265 | 102 | 64 | 26 |
| NVDA | grid ibs10 none step0.6 tp0.2 stop3.0 ne1 sigoff | -17 | 15 | 14 | 1 | 10 | 0 | 22 | 10 | 64 | 52 | -26 | 121 | 63 | 36 | 15 |
| NVDA | grid ibs10 none step0.6 tp0.3 stop3.0 ne1 sigoff | -36 | 20 | 24 | 7 | 20 | 8 | 11 | 14 | 79 | 52 | -19 | 141 | 70 | 39 | 13 |
| NVDA | grid ibs10 none step0.6 tp0.3 stop3.0 ne1 5day | -26 | 20 | 24 | 7 | 5 | 8 | 11 | 20 | 83 | 48 | -19 | 141 | 67 | 39 | -1 |
| NVDA | grid ibs10 none step0.6 tp0.5 stop0.0 ne1 sigoff | -22 | 28 | 16 | 31 | 25 | -7 | 18 | 19 | 97 | 71 | -59 | 170 | 84 | 54 | 29 |
| NVDA | grid ibs10 none step0.6 tp0.5 stop0.0 ne1 5day | -20 | 26 | 11 | 32 | 14 | -4 | 16 | 30 | 119 | 76 | -40 | 174 | 82 | 54 | 20 |
| NVDA | grid ibs10 none step0.6 tp0.5 stop0.0 ne2 sigoff | -28 | 36 | 30 | 26 | 53 | -18 | 24 | 22 | 100 | 91 | -76 | 179 | 114 | 59 | 54 |
| NVDA | grid ibs10 none step0.6 tp0.5 stop0.0 ne2 5day | -27 | 26 | 25 | 28 | 43 | -19 | 19 | 32 | 128 | 79 | -46 | 184 | 106 | 59 | 27 |
| NVDA | grid ibs10 none step0.6 tp0.5 stop1.5 ne1 sigoff | -23 | 25 | 1 | 41 | 15 | -11 | -6 | 14 | 76 | 39 | -30 | 164 | 36 | 34 | 8 |
| NVDA | grid ibs10 none step0.6 tp0.5 stop1.5 ne1 5day | -11 | 26 | 9 | 41 | 19 | 4 | -5 | 30 | 94 | 53 | -30 | 172 | 54 | 34 | 15 |
| NVDA | grid ibs10 none step0.6 tp0.5 stop1.5 ne2 sigoff | -36 | 36 | 28 | 36 | 44 | -6 | -5 | 10 | 100 | 61 | -43 | 179 | 31 | 28 | 47 |
| NVDA | grid ibs10 none step0.6 tp0.5 stop1.5 ne2 5day | -17 | 26 | 25 | 36 | 44 | 17 | -4 | 32 | 128 | 63 | -43 | 184 | 59 | 28 | 29 |
| NVDA | grid ibs10 none step0.6 tp0.5 stop3.0 ne1 sigoff | -33 | 28 | 16 | 31 | 25 | 1 | 16 | 19 | 85 | 71 | -87 | 170 | 84 | 54 | 28 |
| NVDA | grid ibs10 none step0.6 tp0.5 stop3.0 ne1 5day | -22 | 26 | 11 | 31 | 14 | 12 | 17 | 30 | 119 | 76 | -40 | 174 | 82 | 54 | 20 |
| NVDA | grid ibs10 none step0.6 tp0.5 stop3.0 ne2 sigoff | -28 | 36 | 30 | 10 | 53 | -9 | 15 | 22 | 78 | 91 | -126 | 179 | 114 | 59 | 42 |
| NVDA | grid ibs10 none step0.6 tp0.5 stop3.0 ne2 5day | -27 | 26 | 25 | 11 | 43 | 2 | 16 | 32 | 128 | 79 | -46 | 184 | 106 | 59 | 27 |
| NVDA | grid low5 none step0.6 tp0.3 stop1.5 ne1 5day | -2 | 6 | 18 | -8 | 15 | -6 | -11 | 12 | 55 | 6 | -30 | 13 | 91 | 48 | 27 |
| NVDA | grid dip2 none step0.15 tp0.5 stop3.0 ne1 sigoff | -36 | 19 | 30 | 29 | 40 | 48 | 26 | 33 | 139 | 78 | -42 | 174 | 116 | 78 | 6 |
| NVDA | grid dip2 none step0.15 tp0.5 stop3.0 ne2 sigoff | -53 | 15 | 38 | 38 | 64 | 58 | 3 | 50 | 166 | 104 | -75 | 257 | 161 | 102 | 2 |
| NVDA | grid dip2 none step0.25 tp0.5 stop3.0 ne1 sigoff | -35 | 19 | 32 | 33 | 41 | 39 | 20 | 34 | 138 | 78 | -47 | 176 | 114 | 79 | 9 |
| NVDA | grid dip2 none step0.25 tp0.5 stop3.0 ne2 sigoff | -53 | 16 | 45 | 36 | 72 | 54 | -5 | 47 | 169 | 99 | -80 | 268 | 163 | 113 | 12 |
| NVDA | grid dip2 none step0.4 tp0.5 stop3.0 ne1 sigoff | -34 | 19 | 32 | 32 | 46 | 37 | 19 | 32 | 119 | 83 | -47 | 185 | 123 | 76 | 13 |
| NVDA | grid dip2 none step0.4 tp0.5 stop3.0 ne2 sigoff | -31 | 41 | 49 | 15 | 78 | 47 | -1 | 34 | 144 | 95 | -74 | 273 | 192 | 114 | 26 |
| NVDA | grid dip2 none step0.6 tp0.3 stop3.0 ne2 sigoff | -33 | 40 | 60 | -32 | 58 | 19 | -20 | 27 | 128 | 53 | -9 | 181 | 150 | 110 | -11 |
| NVDA | grid dip2 none step0.6 tp0.5 stop3.0 ne1 sigoff | -35 | 20 | 33 | 31 | 49 | 36 | 22 | 29 | 119 | 76 | -47 | 195 | 131 | 84 | 10 |
| NVDA | grid dip2 none step0.6 tp0.5 stop3.0 ne2 sigoff | -29 | 35 | 58 | 1 | 86 | 33 | 7 | 34 | 138 | 89 | -98 | 229 | 206 | 110 | 14 |
| AMD | grid rsi2 none step0.6 tp0.3 stop0.0 ne2 sigoff | 50 | 27 | 56 | 0 | -175 | 123 | 25 | 51 | 193 | 79 | 76 | 130 | 128 | 86 | 177 |
| V | grid dip2 none step0.6 tp0.3 stop1.5 ne2 sigoff | 88 | 45 | 107 | 71 | 42 | 83 | -2 | 73 | -10 | -66 | 16 | -58 | 65 | 63 | 21 |
| V | grid dip2 none step0.6 tp0.5 stop1.5 ne1 5day | 93 | 101 | 43 | 126 | 52 | 61 | 35 | 64 | 47 | -12 | -1 | -9 | 22 | 85 | 43 |

## Walk-forward of the selection (wf.py, res/walkforward_full.csv)
Method:
- On 2012-19 only, keep grid settings that pass every in-sample check: profit, drop, trades, win rate, both baselines and 2x costs.
- Rank them by 2012-19 profit.
- Test the top 5 on 2020-26 with the same checks.

| ticker | picks | pass_all_checks_2020_26 | profitable_2020_26 | min_profit | max_profit | max_drop |
|---|---|---|---|---|---|---|
| AAPL | 5 | 1 | 5 | 367 | 496 | 143 |
| AMD | 5 | 0 | 4 | -97 | 810 | 380 |
| AMZN | 5 | 0 | 4 | -10 | 71 | 83 |
| AVGO | 5 | 0 | 5 | 162 | 266 | 120 |
| GOOGL | 5 | 0 | 5 | 108 | 176 | 79 |
| JPM | 5 | 0 | 0 | -87 | -23 | 121 |
| LLY | 5 | 0 | 5 | 16 | 963 | 872 |
| META | 5 | 0 | 5 | 743 | 906 | 315 |
| MSFT | 5 | 4 | 5 | 826 | 1123 | 213 |
| NFLX | 5 | 0 | 5 | 19 | 31 | 20 |
| NVDA | 5 | 5 | 5 | 383 | 589 | 111 |
| TSLA | 5 | 0 | 0 | -190 | -7 | 419 |
| V | 5 | 0 | 5 | 389 | 591 | 146 |
| XOM | 5 | 0 | 2 | -127 | 129 | 146 |

Details for AAPL, MSFT, NVDA, AMD and V:

| ticker | rank | setting | in_pnl | in_dd | in_n | out_pnl | out_dd | out_n | out_win | out_coin_m2sd | out_rand_m2sd | out_pass |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| AAPL | 1 | ibs none step0.6 tp0.3 stop0.0 ne2 sigoff | 499 | 107 | 222 | 496 | 103 | 221 | 0.919 | 490 | 459 | True |
| AAPL | 2 | ibs none step0.6 tp0.2 stop0.0 ne2 sigoff | 442 | 93 | 238 | 380 | 97 | 232 | 0.935 | 440 | 457 | False |
| AAPL | 3 | dip2 none step0.6 tp0.2 stop0.0 ne2 sigoff | 425 | 101 | 245 | 405 | 121 | 232 | 0.94 | 378 | 504 | False |
| AAPL | 4 | ibs none step0.6 tp0.3 stop3.0 ne2 sigoff | 397 | 149 | 224 | 367 | 143 | 224 | 0.92 | 423 | 319 | False |
| AAPL | 5 | ibs none step0.6 tp0.3 stop0.0 ne1 sigoff | 375 | 90 | 220 | 379 | 92 | 220 | 0.891 | 388 | 380 | False |
| MSFT | 1 | dip2 none step0.6 tp0.5 stop0.0 ne2 sigoff | 1178 | 152 | 228 | 1123 | 105 | 178 | 0.888 | 916 | 906 | True |
| MSFT | 2 | ibs none step0.6 tp0.5 stop0.0 ne2 sigoff | 968 | 152 | 222 | 971 | 208 | 183 | 0.907 | 850 | 858 | True |
| MSFT | 3 | dip2 none step0.6 tp0.5 stop0.0 ne1 sigoff | 966 | 107 | 226 | 852 | 85 | 175 | 0.846 | 746 | 742 | True |
| MSFT | 4 | dip2 none step0.6 tp0.5 stop3.0 ne2 sigoff | 914 | 153 | 230 | 1060 | 146 | 181 | 0.89 | 910 | 794 | True |
| MSFT | 5 | dip2 none step0.4 tp0.5 stop0.0 ne2 5day | 903 | 173 | 234 | 826 | 213 | 191 | 0.88 | 921 | 695 | False |
| NVDA | 1 | ibs none step0.25 tp0.5 stop3.0 ne2 5day | 420 | 80 | 235 | 573 | 111 | 221 | 0.887 | 534 | 390 | True |
| NVDA | 2 | ibs none step0.6 tp0.5 stop0.0 ne2 5day | 383 | 62 | 235 | 583 | 82 | 219 | 0.895 | 479 | 514 | True |
| NVDA | 3 | ibs none step0.4 tp0.5 stop3.0 ne2 5day | 380 | 79 | 233 | 589 | 96 | 223 | 0.892 | 541 | 440 | True |
| NVDA | 4 | ibs none step0.6 tp0.5 stop3.0 ne2 5day | 378 | 79 | 236 | 553 | 82 | 220 | 0.895 | 484 | 412 | True |
| NVDA | 5 | ibs none step0.25 tp0.5 stop3.0 ne1 5day | 345 | 56 | 232 | 383 | 69 | 219 | 0.854 | 336 | 271 | True |
| AMD | 1 | ibs calm step0.4 tp0.5 stop1.5 ne2 sigoff | 1098 | 175 | 153 | -97 | 337 | 112 | 0.795 | 159 | 713 | False |
| AMD | 2 | turn_tue none step0.4 tp0.5 stop3.0 ne2 sigoff | 712 | 295 | 89 | 752 | 318 | 88 | 0.864 | 739 | 1039 | False |
| AMD | 3 | turn_tue none step0.4 tp0.3 stop0.0 ne2 sigoff | 672 | 264 | 89 | 629 | 380 | 93 | 0.914 | 534 | 735 | False |
| AMD | 4 | turn_tue none step0.6 tp0.3 stop0.0 ne2 sigoff | 645 | 250 | 89 | 506 | 332 | 92 | 0.924 | 445 | 768 | False |
| AMD | 5 | turn_tue none step0.25 tp0.5 stop3.0 ne2 sigoff | 572 | 297 | 89 | 810 | 357 | 88 | 0.841 | 804 | 1028 | False |
| V | 1 | ibs none step0.25 tp0.5 stop0.0 ne2 sigoff | 1042 | 199 | 283 | 508 | 138 | 178 | 0.86 | 777 | 859 | False |
| V | 2 | ibs none step0.4 tp0.5 stop0.0 ne2 sigoff | 990 | 198 | 284 | 585 | 112 | 184 | 0.875 | 809 | 846 | False |
| V | 3 | ibs none step0.15 tp0.5 stop0.0 ne2 sigoff | 956 | 203 | 278 | 591 | 146 | 179 | 0.855 | 840 | 806 | False |
| V | 4 | ibs none step0.6 tp0.5 stop0.0 ne2 sigoff | 953 | 196 | 282 | 518 | 125 | 180 | 0.889 | 700 | 775 | False |
| V | 5 | dip2 none step0.4 tp0.5 stop0.0 ne2 sigoff | 942 | 176 | 265 | 389 | 112 | 178 | 0.86 | 456 | 867 | False |

Simpler walk-forward without the baseline checks (res/walkforward.csv): picks are profitable 2020-26 on most stocks, but
mostly through the long drift. That is why the random-day baseline is the test that matters.

## Caveats
- Daily bars cannot show the intraday path. The worst-case ordering is a stand-in for that, not proof.
- About 26,000 settings were tried. The passers cluster in two families (NVDA ibs10/dip2, MSFT ibs calm), which is better
  than scattered single hits. Most grid passers ranked low on 2012-19, so the walk-forward picks are not the same settings.
- Stocks drift up strongly, so random long days earn a lot. Many profitable settings (AAPL, AMZN, AVGO, GOOGL, META, V)
  fail only because they do not beat random days by 2 sd.
- 1-share sizing means NVDA's 2012-15 trades count as today's ~$180 share. The early years add little either way.
- Halal: results only, no filtering.

## Files
- dl.py: download from Yahoo and Nasdaq. Raw data is not committed.
- audit.py: the data audit.
- deng.py: the daily engine.
- dlib.py: signals, costs and the run wrapper.
- rules.py: the paper rules.
- validate_us500.py: the engine check on US500.
- stocks.py: the rules, the grid and the full checks. Pool(3).
- summary.py: merges the grid results and writes the passer and walk-forward tables.
- wf.py: the full-process walk-forward.
- mkmd.py: builds the tables in this file.
- res/: all the CSVs.

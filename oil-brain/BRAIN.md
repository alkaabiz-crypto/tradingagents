# Oil brain: what we know about the US oil market, and what we tested

> **Account (always):** Exness Standard, swap-free: no commission, no swap, cost = spread only. See ACCOUNT.md and costs.py.

A living memory. Every run reads this first and adds to it. Facts carry a source; results carry
the date, the script and the verdict. Nothing is deleted: a failed idea stays, so it is not
retried by accident.

## Rules of the lab (fixed 2026-11-24)

- **Splits:** IS up to 2013, OOS 2014-2019, HOLDOUT 2020 on. Parameters are chosen on IS or
  taken from the paper. HOLDOUT is never tuned on.
- **PASS** (`engine.py`): OOS and HOLDOUT Sharpe > 0.3 after costs, post-2014 Sharpe above the
  benchmark, post-2014 t >= 2, placebo p <= 0.05 (500 time-shifted copies of the same
  positions), still positive at 2x costs.
- **Costs:** 5 bp per unit of turnover on ETFs (spread + slippage); double for the stress test.
- **A PASS is a candidate, not proof.** It must also hold on most neighbouring parameters and
  then survive a forward paper test (real dates after the test was written). Count how many
  rules were tried: with ~20 tries, one t = 2 result is expected by luck alone.
- **Instruments:** USO (real ETF; its returns include the roll cost of the front month). Not
  CL=F: Yahoo's continuous front-month series jumps at every roll and fakes returns.
- Paper money only. Research, not financial advice.

## How the market works (mechanisms)

- **Roll and curve shape.** USO holds the front WTI future and rolls monthly. In contango
  (later months dearer) each roll loses money; in backwardation it gains. USO fell 74% from
  2006 to 2026 while spot WTI rose: mostly roll drag. USL spreads over 12 months, so
  USO minus USL return is a free proxy for the curve shape.
- **Weekly calendar.** API inventory estimate Tuesday 16:30 ET; EIA Weekly Petroleum Status
  Report Wednesday 10:30 ET; Baker Hughes rig count Friday 13:00 ET; NYMEX settlement
  14:28-14:30 ET; CFTC Commitments of Traders Friday 15:30 ET (Tuesday data).
- **Holidays thin the market:** Thanksgiving (closed Thursday, early close Friday).
- Literature: see "Academic evidence" below.

## Academic evidence

From a literature review on 2026-11-24 (web search summaries of abstracts; paper tables not
read directly because ssrn.com / nber.org were unreachable, so treat unlisted numbers as
unverified). Grades: **A** replicated and alive after 2010; **B** published, thin or mixed;
**C** weak, decayed or not tradable.

| topic | key papers | what they say | grade |
|---|---|---|---|
| Curve shape / carry | Szymanowska et al. 2014 JF; Gorton, Hayashi & Rouwenhorst 2013 RoF; Koijen et al. 2018 JFE "Carry"; Erb & Harvey 2006 FAJ | Backwardation (low inventories) earns a premium, mostly **across** commodities. For crude alone, "long when backwardated" is weak (Peterson 2015: mostly random) | A cross-section, B-/C single oil |
| Basis-momentum | Boons & Porras Prado 2019 JF | 12m return of nearby minus 2nd contract predicts returns, beats basis and momentum (cross-section) | A- cross-section |
| Time-series momentum | Moskowitz, Ooi & Pedersen 2012 JFE; Hurst, Ooi & Pedersen 2017 | 12m sign, vol-scaled, works across 58 futures; century of evidence Sharpe ~0.77 for a diversified portfolio. Whipsaw years 2009-2013 | A portfolio, noisy for oil alone |
| Cross-sectional momentum | Miffre & Rallis 2007 JBF; Fuertes, Miffre & Rallis 2010 | Long winners / short losers across 20-30 commodities | B+, needs a broad universe |
| Hedging pressure (COT) | De Roon et al. 2000 JF; Kang, Rouwenhorst & Tang 2020 JF; Maréchal 2023 | Short-term changes in hedgers' positions earn a liquidity premium (prices rise after hedgers buy); the level premium does not survive | B+ for changes; C for levels in crude |
| EIA report | Halova, Kurov & Kucher 2014; Ye & Karali 2016; Geman & Li; Rousse & Sévi | A surprise build lowers prices within minutes; overshoot then partial reversal; informed trading before 10:30 | A direction (needs consensus data) |
| EIA-day intraday momentum | Wen, Indriawan, Lien & Xu 2023 Energy J; Wen et al. 2021 | 10:30-11:00 return predicts the last half hour on EIA days (USO) | B |
| Goldman roll front-running | Mou 2011 | 3.6%/yr transferred from index rolls (pre-2010); now arbitraged | C |
| USO roll days | Bessembinder et al. 2016 JFE | ~30 bp cost per roll; deeper books and narrower spreads on roll days; no predatory front-running | B (fact) |
| Seasonality / weekday | CXO; JP Morgan 2015; Auer 2014 | Mar-May strong, Nov-Dec weak, but too noisy; seasonality factor failed since 2010; Monday weak, not significant | C |
| Oil -> stocks | Driesprong et al. 2008 JFE; Ready 2018; Thorbecke 2019 | Lagged negative effect pre-2008; decayed; shale era flipped the sign at times | C |
| OPEC cuts | Demirer & Kutan 2010; IMF 2022 | Drift after cut announcements (1983-2008); later: ~3% jump that fades | B- |
| Variance risk premium | Trolle & Schwartz 2010 | Implied oil vol exceeds realized on average; needs options | B, not tradable here |
| Short-term reversal | mixed (Fin. Res. Letters 2020) | No reliable reversal profit across 29 commodities 1979-2017 | C |
| Liquidity / costs | Chung, Van Ness & Van Ness; Chan et al. (1990s) | Spreads U-shaped by time of day, widest after the open | practical rule: skip the first 5-15 minutes |

**What the literature implies for us:** the robust oil premia (carry, momentum, basis-momentum,
hedging pressure) are slow (monthly) and strongest in a **diversified cross-section** of
commodities, not in oil alone. Short-horizon effects (EIA, OPEC, reversal) are either about
information we do not have (consensus forecasts) or too small after costs.

## Results log

### 2026-11-24, study 1 (`study1.py`): academic signals, daily data. 0 PASS of 9

| rule | OOS | HOLDOUT | post-2014 Sharpe (bench) | t | placebo p | verdict |
|---|---|---|---|---|---|---|
| H1 SPY only after oil fell last month (Driesprong et al. 2008) | 1.09 | 0.56 | 0.74 (0.80) | 2.66 | 0.21 | FAIL: just market exposure |
| H2 carry long/short, USO-USL 21d | 0.26 | 0.73 | 0.54 (0.05) | 1.92 | 0.01 | FAIL (near miss) |
| H2b carry long/flat | -0.08 | 0.83 | 0.48 | 1.74 | 0.01 | FAIL |
| H3 TSMOM 12m vol-scaled (Moskowitz et al. 2012) | 0.41 | 0.31 | 0.35 | 1.26 | 0.13 | FAIL |
| H3b TSMOM 1m vol-scaled | 0.42 | 0.52 | 0.47 | 1.70 | 0.05 | FAIL (t only) |
| H4 long 1 day after a -2 sd USO day | 0.13 | -0.22 | -0.12 | -0.41 | 0.52 | FAIL |
| H5 long USO on Wednesdays (EIA day) | -0.17 | -0.47 | -0.34 | -1.21 | 0.61 | FAIL |
| H6 long USO 5 days after OVX +20% | -0.50 | -0.38 | -0.34 | -1.23 | 0.89 | FAIL |
| H7 XLE catches up with oil next day | -0.40 | 0.38 | 0.08 (0.36) | 0.28 | 0.19 | FAIL |

### 2026-11-24, study 2 (`study2.py`): robustness grid for the near misses. Chosen after study 1

- **Carry is not robust:** lookbacks 21 and 126 days are close (t 1.9), 10 and 63 days are
  zero or negative. Not a candidate on its own.
- **Monthly-rebalanced time-series momentum is the first candidate:** all 5 lookbacks have a
  positive post-2014 Sharpe (0.33 to 0.70); 10, 42 and 126 days PASS every gate, 21 days
  misses only on t (1.70), 63 days fails. Weekly rebalancing is worse (more cost, more noise).
- **Carry + momentum average (21d each) PASSES:** post-2014 Sharpe 0.60, t 2.15, placebo 0.01.
- **Caveats:** IS (2008-2013) Sharpe is negative for most momentum lookbacks; post-2014
  includes two huge oil crashes (2014-15, 2020) where trend rules shine. 23 rules tried so
  far. Treat as candidates for a forward paper test, not as an edge.

### 2026-11-24, study 3 (`study3.py`): is momentum just the crashes? Mostly yes

Post-2014 Sharpe with the two crash windows removed (2014-07..2016-02, 2020-01-15..2020-06):

| rule | post-2014 | without crashes | t without | long leg | short leg | years positive |
|---|---|---|---|---|---|---|
| TSMOM 10d | 0.58 | 0.16 | 0.51 | 0.35 | 0.47 | 9/13 |
| TSMOM 21d | 0.47 | 0.13 | 0.41 | 0.25 | 0.41 | 10/13 |
| TSMOM 42d | 0.56 | 0.11 | 0.36 | 0.32 | 0.47 | 9/13 |
| TSMOM 63d | 0.33 | -0.01 | -0.02 | 0.14 | 0.32 | 6/13 |
| TSMOM 126d | 0.70 | 0.33 | 1.08 | 0.41 | 0.56 | 10/13 |
| carry + TSMOM | 0.60 | 0.17 | 0.54 | 0.51 | 0.37 | 8/13 |

TSMOM 42d by year: 2014 +45%, 2015 +39%, 2016 -4%, 2017 +21%, 2018 +21%, 2019 -17%, 2020 +48%,
2021 +4%, 2022 +13%, 2023 -11%, 2024 -21%, 2025 +13%, 2026 +20% (to Nov 23).

**Reading:** oil momentum is "crisis alpha": most of the profit comes from riding the big
crashes short. In normal years it is close to zero (t < 1.1). That matches the trend-following
literature. Useful as insurance inside a portfolio; not a steady edge for short-term trading.

### 2026-11-24, study 4 (`study4.py`): EIA Wednesday 10:30 reaction, hourly USO. 0 PASS of 4

~150 Wednesdays (2023-12 to 2026-11), 5 bp round trip. Every |t| < 2:
following the 10:30-11:30 move to the close: -6.2 bp (t -0.59); fading it: -3.8 bp (t -0.36);
only big reactions (> 0.75%): +10.8 bp (t 0.40, n 42); drifting into the report
(Tue close -> Wed 10:30): -6.6 bp (t -0.39). Other weekdays at the same hour look the same, so
the report adds noise, not a pattern. Matches the lab's earlier hourly finding
(skipping Wednesdays did not help). CL=F hourly bars start on the hour, not at :30, so the
futures test was not valid; USO answers the question.

### 2026-11-24, study 5 (`study5.py`): literature's top intraday and curve ideas. 0 PASS of 9

Intraday momentum into the last half hour (Wen et al. 2021, 2023), hourly USO 2023-12 to 2026-11:

| rule | n | mean at 2 bp | t | win |
|---|---|---|---|---|
| EIA Wed: sign(10:30-11:30) -> 15:30-16:00 | 146 | -3.5 bp | -2.00 | 42% |
| same, only big first moves | 79 | -3.0 bp | -1.26 | 43% |
| control: other days | 577 | -1.6 bp | -1.36 | 41% |
| non-EIA: sign(prev close -> 10:30) -> 15:30-16:00 | 577 | -3.0 bp | -2.63 | 39% |
| control: Wednesdays | 146 | -0.4 bp | -0.22 | 49% |

The published effect is **absent** after publication: gross returns are about zero to slightly
negative, so costs make it a loser. Do not retry with other bar times (that would be a search).

Basis-momentum proxy (USO minus USL return), month-end, 2009 on:
252d long/short: OOS 0.42, HOLDOUT 0.37, post-2014 Sharpe 0.39, t 1.39, placebo 0.05, FAIL;
252d long/flat: t 1.31, FAIL; 63d long/short: t 1.18, FAIL; 63d long/flat: t 1.11, FAIL.
Positive like the paper says, but for oil alone too weak to clear t >= 2.

### 2026-11-24, study 6 (`study6.py`): diversified commodity trend and carry. 0 PASS of 4

12 commodity ETFs (USO, UNG, UGA, GLD, SLV, DBB, DBA, CORN, WEAT, SOYB, PALL, PPLT), equal risk,
month-end, 5 bp. Benchmark DBC (post-2014 Sharpe 0.22).

| rule | IS | OOS | HOLDOUT | post-2014 | t | placebo p | max DD | verdict |
|---|---|---|---|---|---|---|---|---|
| P1 trend blend 1/3/12m (Hurst et al.) | 0.07 | -0.06 | 0.78 | 0.42 | 1.49 | 0.10 | -11% | FAIL |
| P2 trend 12m (Moskowitz et al.) | 0.12 | 0.11 | 0.56 | 0.35 | 1.26 | 0.15 | -17% | FAIL |
| P3 carry, oil and gas only | 0.65 | 0.43 | 0.31 | 0.37 | 1.32 | 0.09 | -6% | FAIL |
| P4 trend blend + carry | 0.22 | -0.08 | 0.79 | 0.41 | 1.48 | 0.08 | -12% | FAIL |

P1 by year: losing or flat 2014-2019, strong 2020-2022, mixed since. Matches the literature's
post-2009 trend whipsaw. Carry is the most stable (positive in all three periods, smallest
drawdown) but only two ETF pairs exist, so it is thin. At month-end Nov 2026 P1 was short
almost everything except a small long in USO.

### 2026-11-24, study 7 (`study7.py`): extreme days, Brent-WTI, crack spread. 0 PASS of 7

| rule | IS | OOS | HOLDOUT | post-2014 | t | placebo p | verdict |
|---|---|---|---|---|---|---|---|
| X1 fade a +/-2.5 sd USO day, hold 1d | -0.33 | 0.40 | -0.67 | -0.35 | -1.24 | 0.78 | FAIL |
| X2 same, hold 3d | -0.25 | -0.36 | -0.53 | -0.45 | -1.63 | 0.92 | FAIL |
| X3 same, hold 5d | -0.08 | -0.74 | -0.70 | -0.70 | -2.49 | 0.99 | FAIL |
| X4 fade, hold 3d, OVX high | 0.04 | -0.01 | -0.70 | -0.46 | -1.64 | 0.94 | FAIL |
| X5 fade, hold 3d, OVX low | -0.38 | -0.72 | 0.45 | -0.08 | -0.28 | 0.60 | FAIL |
| S1 Brent-WTI z>2 reversion | -0.65 | 0.42 | -0.47 | -0.11 | -0.38 | 0.38 | FAIL |
| C1 crack spread z>1, long USO | 0.12 | -0.38 | 0.30 | 0.04 | 0.15 | 0.38 | FAIL |

**Fading big oil days loses, and the loss grows with the holding period** (t -2.49 at 5 days):
after a shock, oil tends to keep going, not snap back. This contradicts the reversal idea and
fits short-term momentum. The flipped rule ("follow a +/-2.5 sd day for 5 days") was NOT
pre-registered and its IS was flat (+0.08), so it is only a hypothesis for a forward test.

### 2026-11-24, study 8 (`study8.py`, data `fetch_cot.py`): CFTC positioning in WTI. 0 PASS of 5

CFTC Commitments of Traders (legacy 1986-, disaggregated 2006-), WTI code 067651. Positions are
as of Tuesday and released Friday 15:30 ET; the signal is used from the next trading day's close
(no look-ahead), traded on USO.

| rule | IS | OOS | HOLDOUT | post-2014 | t | placebo p | verdict |
|---|---|---|---|---|---|---|---|
| K1 hedgers (commercials) bought last week -> long (Kang et al. 2020) | 0.09 | 0.09 | 0.37 | 0.26 | 0.92 | 0.12 | FAIL |
| K2 producers/merchants bought -> long | -0.32 | 0.10 | -0.27 | -0.12 | -0.43 | 0.57 | FAIL |
| K3 fade managed-money weekly change | 0.49 | -0.14 | 0.13 | 0.02 | 0.08 | 0.41 | FAIL |
| K4 hedgers' 4-week change | 0.27 | -0.08 | 0.06 | 0.01 | 0.02 | 0.46 | FAIL |
| K5 hedging pressure level high -> long (insurance premium) | 0.11 | -0.68 | -0.13 | -0.36 | -1.30 | 0.97 | FAIL |

**Reading:** the liquidity premium keeps the paper's sign (K1 positive in every period) but is
far too weak for crude alone once the 3-day publication lag is respected. The papers measure
it across many commodities, and often from the Tuesday position date, which a trader cannot
use until Friday. The level premium is negative, as Maréchal (2023) found.
Latest report (2026-11-17): commercials net -4.5% of open interest, +0.8 pt on the week;
managed money net +0.8%, -0.5 pt (speculators trimming longs).

### 2026-11-24, study 9 (`study9.py`): month-end pension rebalancing. 0 PASS of 2

Harvey, Mazzoleni & Melone (2025): balanced funds sell whatever outperformed over the month near
month-end. Rule: 4 trading days before month-end, bet on IEF minus SPY against the month-to-date
winner for the last 3 days (10 bp a round trip for two legs).

| rule | IS | OOS | HOLDOUT | post-2014 | t | placebo p | verdict |
|---|---|---|---|---|---|---|---|
| R1 against the month-to-date winner | 0.20 | 0.27 | -0.27 | -0.06 | -0.23 | 0.14 | FAIL |
| R2 only when the gap is > 2% | 0.35 | 0.25 | -0.03 | 0.07 | 0.24 | 0.09 | FAIL |

Right sign before 2020, gone since. The month-end bond effect that the audit found real (IEF over the
last 3 days) is about bond index extension, not this stock-bond rebalancing flow.

### 2026-11-24, study 10 (`study10.py`): natural gas storage report (Thursday 10:30) on UNG. 0 PASS of 3

722 days of hourly UNG (2023-12 to 2026-11), 144 report Thursdays. At 2 bp a round trip:
continuation of the 10:30 bar to the close -16.6 bp (t -1.13); fading it +12.6 bp (t 0.86); last half
hour in its direction -4.6 bp (t -1.97). Nothing passes on report days.
Side note (a control, not a pre-registered rule): on the other weekdays the 10:30 bar's direction
continued to the close, +14.8 bp at 2 bp (t 2.32) but t 1.85 at 5 bp. Below every bar; logged only as
a possible forward-test idea, not a result.
**OPEC production-cut drift:** not testable with free data: only ~6-8 surprise cut announcements since
2014, too few for t >= 2 under any rule. Removed from the queue.

### 2026-11-24, study 11 (`study11.py`): overnight move -> daytime move, USO and XLE. 0 PASS of 6

Sources: Energy Economics 2017 (inventory announcements, intraday CL); Wen et al. 2021 (USO, overnight
carries the signal); INE China 2021 (night predicts day negatively). Trade open -> close in the
direction (or against) the overnight gap, 10 bp a day traded.

| rule | gross post-2014 Sharpe | net post-2014 | t | verdict |
|---|---|---|---|---|
| continuation, USO | -0.04 | -0.99 | -3.56 | FAIL |
| reversal, USO | 0.04 | -0.91 | -3.27 | FAIL |
| continuation, big gaps only, USO | 0.10 | -0.53 | -1.90 | FAIL |
| continuation, XLE | 0.06 | -1.12 | -4.03 | FAIL |
| reversal, XLE | -0.06 | -1.24 | -4.44 | FAIL |
| continuation, big gaps only, XLE | 0.05 | -0.72 | -2.59 | FAIL |

Before costs the overnight gap says nothing about the US daytime move in either direction (gross
Sharpe within +/-0.1); paying the spread twice a day turns every version into a steady loser.
Sources: https://www.sciencedirect.com/science/article/abs/pii/S0140988316302110 ,
https://ideas.repec.org/a/eee/ecmode/v95y2021icp374-384.html , https://ideas.repec.org/a/eee/ecmode/v96y2021icp209-219.html

### 2026-11-24, oil brain v2 (`brain_v2.py`, `study12.py`, `history.py`, `KNOWLEDGE.md`)

New data: EIA weekly petroleum (www.eia.gov allowed 2026-11-24; `fetch_eia.py`): commercial crude,
SPR, Cushing, production, refinery utilization, gasoline, distillate, imports, exports, product
supplied, 1982-2026. Each input is lagged to its public release (EIA Wednesday, CFTC Friday).
Brain v2 = average of 7 votes with signs fixed beforehand: trend, curve, stocks vs 5-year same week,
4-week draws vs normal, Cushing vs normal, fund crowding (contrarian), dollar.

| rule (weekly, Wednesday close, USO) | IS | OOS | HOLDOUT | post-2014 | t | placebo p | verdict |
|---|---|---|---|---|---|---|---|
| B1 brain long/short, |c| >= 0.25 | 0.17 | 0.83 | -0.07 | 0.28 | 1.02 | 0.13 | FAIL |
| B2 brain long/flat | -0.09 | 0.61 | -0.01 | 0.10 | 0.37 | 0.30 | FAIL |
| B3 brain scaled by composite | 0.33 | 0.63 | 0.17 | 0.35 | 1.26 | 0.09 | FAIL |
| C1 stocks vs normal alone | -0.18 | 0.37 | 0.02 | 0.16 | 0.57 | 0.20 | FAIL |
| C2 4-week draws alone | 1.03 | 0.86 | -0.38 | 0.11 | 0.40 | 0.35 | FAIL |
| C3 Cushing alone | -0.36 | -0.43 | 0.34 | 0.03 | 0.12 | 0.35 | FAIL |
| C4 fund crowding alone (contrarian, weekly) | -0.15 | -0.02 | -0.15 | -0.09 | -0.33 | 0.55 | FAIL |

B1 by year: 2014 +41%, 2015 +52%, 2018 +74%, 2020 **-73%** (tight stocks read as bullish into
COVID), 2023 -19%, 2025 -20%, 2026 +58%. US weekly fundamentals predicted oil until 2019 and not
since 2020. History study (38 swings of 25%+ since 2008): 11 of 19 rallies began with funds' net long
in the bottom quarter of 3 years and none with funds above 70%; 7 of 19 crashes began with funds
crowded, 10 of 19 in backwardation; the brain was bearish (median -0.43) at rally starts.
**Use:** `python3 oil-brain/oil_brain.py now` gives the reading; `brain_forward.py` scores it from
2026-11-25. Rules tried: +7 (study 12).

### 2026-11-24, study 13 (`study13.py`): turning-point brain (funds' positioning extremes). 0 PASS of 4

Built from the history study's pattern on the same data (biased in its favour), and it still fails:

| rule | IS | OOS | HOLDOUT | post-2014 | t | verdict |
|---|---|---|---|---|---|---|
| T1 long when funds' net long < 25th percentile | -0.35 | 0.06 | -0.18 | -0.08 | -0.29 | FAIL |
| T2 same + USO above its 20-day average (turn confirmed) | 0.25 | 0.11 | -0.09 | -0.02 | -0.06 | FAIL |
| T3 short: crowded (>70%) + backwardation + below 20-day average | -0.03 | 0.12 | -0.03 | 0.05 | 0.18 | FAIL |
| T4 T2 + T3 | 0.14 | 0.15 | -0.10 | 0.00 | 0.01 | FAIL |

T2: 104 trades, 30% winners, +0.2% average trade, in the market 16% of the time; 2026 +47% but
2024 -11%, 2025 -21%. **Why the history pattern does not trade:** funds stay "given up" for months
while oil keeps falling; the 11 rallies that began there are found only in hindsight, among many
more weeks when nothing followed. Positioning tells you where the risk is, not when it turns.
Rules tried: +4.

### 2026-11-24, combo lab (`combo/`): STRATEGY (daily regime) x INDICATOR (entry) x SKILLS (exits, sizing)

**Round 1, hourly** (`combo_lab.py`, 6 markets, Dec 2023 - Nov 2026, 390 systems): selected on Dec 2023 -
Jun 2025, judged on Jul 2025 - Nov 2026. The 15 best in-sample systems were 53% positive out of sample
(luck ~50%); in-sample vs out-of-sample t correlation 0.15. No survivor. Lessons: trend filters beat
trading both ways; trailing exits beat fixed targets; RSI pullbacks were worst intraday; gold with the
200-day filter and a trailing stop was positive out of sample for 5 of 6 entries (none significant alone).

**Round 2, daily** (`combo_daily.py`, 9 markets, ~20 years, 324 systems): gates = positive avg R in
2014-19 and 2020+ (BTC: 2019-21, 2022+), post t >= 2, positive at 2x cost, and beating random entries
(same exits and regime, 200 runs) at p <= 0.01. 30 pass the period gates (~16 expected by luck),
**12 also beat random entries**:
- 11 x BTC: 20/55-day breakouts, mostly in the 200-day trend's direction, stop 2 x ATR, 4R target or
  trailing; post t 2.0-3.3, placebo p 0.00-0.01 (e.g. BTC R2 D1 T2: 74 trades, avg +0.79R, t 3.28).
- 1 x GLD: above the 200-day average, buy RSI(2) < 10, stop 2 x ATR, trail 3 x ATR: 54 trades, avg
  +0.86R, t 2.09, p 0.01 (4 neighbours t 1.84-1.94).
- Best oil: USO 55-day breakout with the 200-day trend, trailing stop: 2014-19 +1.02R, 2020+ +0.42R,
  t 1.5 (not a pass).
About 714 combos tried across both rounds: a few p = 0.01 passes are expected by luck. The BTC family is
too large and consistent to be luck; gold is borderline.
**Live:** `combo/combo_live.py` paper-trades BTC_BREAKOUT, GLD_PULLBACK and USO_TURTLE (forward only)
with $2,000 each from 2026-11-24, 1% risk per trade, issuing tickets after each close.

### 2026-11-24, CFD cost stress (`combo/cfd_costs.py`): survivors with overnight financing (Exness swaps)

| system | trades | avg hold | avg stop | 0%/yr | mid | high | highest |
|---|---|---|---|---|---|---|---|
| BTC 20-day breakout, trend, 4R (R2 D1 T2) | 74 | 16 days | 7.4% | +0.79R t 3.28 | 10%: +0.73R t 3.03 | 20%: +0.66R t 2.77 | 30%: +0.60R t 2.51 |
| BTC 55-day breakout, trend, 4R | 56 | 17 days | 7.5% | +0.74R t 2.87 | 10%: +0.68R t 2.62 | 20%: +0.61R t 2.37 | 30%: +0.54R t 2.11 |
| GLD uptrend RSI(2) pullback, trail | 54 | 37 days | 2.5% | +0.86R t 2.08 | 3.5%: +0.69R t 1.76 | 7%: +0.53R t 1.41 | 15%: +0.16R t 0.47 |
| USO 55-day breakout, trend, trail | 58 | 28 days | 5.2% | +0.67R t 1.53 | 3.5%: +0.61R | 7%: +0.54R | 15%: +0.40R t 1.02 |

BTC survives even 30% a year of financing because its stops are wide (7%) and holds short (16 days).
Gold needs a swap-free account or the GLD ETF itself: at a typical 7%/yr CFD financing, t falls to 1.4.
Spreads (Exness 2026, third-party lists): XAUUSD ~$0.20, BTCUSD ~$10-30, USOIL ~$0.03-0.05 per unit,
within the backtest's 5-10 bp per side. Exact swaps: MT5 > right-click symbol > Specification.

### 2026-11-24, independent audit of the GLD pullback (`audit2/AUDIT_GLD.md`): WEAK

Rebuilt from its description: 54 trades, +0.86R, t 2.08 (matches). But: with 0.02%/day CFD financing
+0.53R, t 1.40; random entries above the 200-day average with the same exits already earn +0.48R
(the RSI timing adds ~0.35R, placebo p 0.018, or 0.16 if re-entry on a stop-out day is allowed);
the top 3 trades are 72% of the R since 2014 (without them t 1.1); 2006-2013 t 1.03; buy-and-hold GLD
grew 8.5%/yr vs the rule's 6.8% since 2014. Robust to neighbours (11 of 12) and positive on IAU, SLV
and gold futures. Verdict: weak; only on an unlevered ETF (GLD/IAU), never on a financed CFD. The paper
sleeve stays as registered, as a forward test.

### 2026-11-24, Bitcoin breakout deep research (`btc_research/BTC_REPORT.md`, 4 independent agents)

Real, not curve-fit (288/288 neighbours positive; honest yearly re-tuning +0.65R t 2.47; deflated Sharpe
0.90-0.94), but smaller than the headline: random entries with the same trend filter and exits earn
+0.19R since 2019, so the breakout adds ~+0.4-0.6R. Longs carry it (+1.20R, t 5.1 since 2015); shorts
do not (+0.23R; +0.06R across 13 coins). ETH replicates (+0.74R, t 3.0); 12 of 13 coins positive.
Fading: 2022-now +0.57R (t 1.9). Exness execution: mid-cost case +0.68R, t 2.89. Expect +0.3-0.5R per
trade. New paper sleeve BTC_BREAKOUT_LONG (long-only, 0.5% risk) registered today; demo tickets now
0.5% risk with shorts optional at half size.

### 2026-11-24, study 14 (`study14.py`): independent check of another chat's findings

| claim | my result | verdict |
|---|---|---|
| QQQ volatility control (15% / vol, monthly) is the best | post-2014 Sharpe 0.82 vs holding QQQ 0.86, placebo p 0.55 | **not confirmed**: lower risk, no better risk-adjusted return |
| same on SPY | 0.73 vs 0.79, p 0.83 | not confirmed |
| same on GLD | 0.66 vs 0.58, t 2.38, p 0.05 (OOS 0.33, HOLDOUT 0.90) | passes, borderline |
| BTC weekly trend (4w/8w, half each) | Sharpe 1.04 vs 0.83, t 4.32, p 0.00; 2022+ 0.61 vs 0.36, max DD -39% vs -67% | **confirmed** (same family as our BTC trend) |
| ETH weekly trend | 0.89 vs 0.53, t 3.21; 2014-19 0.18 fails; 2022+ 0.85 vs 0.11 | mostly confirmed (fails 1 gate) |
| Permanent Portfolio / risk parity / min variance | 2008-26 Sharpe 0.86 / 0.88 / 0.94 vs SPY 0.62, 60/40 0.75; max DD -19 / -23 / -23% vs -52%; CAGR 6.5 / 8.3 / 8.7% vs 10.8% | **confirmed**: much smaller crashes, lower return |
| DCA: SPY beats oil; BNO beats USO | $100/month since 2011: SPY +13.8%/yr, BNO +10.8%, USO +5.2% | **confirmed** (USO's roll drag) |
| 10-stock momentum account | top-10 vs equal-weight same 113 stocks: t 1.26 post-2014 | **no edge** (its +14% week is noise) |
Not testable here: funding carry, ETF flows, news timing (no data hosts). Rules tried: +10.

## Candidates for forward paper testing

1. TSMOM on USO, monthly rebalance, vol-scaled to 20% a year, lookback 126 days
   (the most robust: positive without crashes too, but t only 1.08). Crisis-alpha profile.
2. Carry + momentum average.
Neither is a 1-3 day trading edge.

## Idea queue (top first)

1. Forward-test "follow a +/-2.5 sd USO day for 5 days" from 2026-11-24 (not pre-registered;
   only forward results count). Log each event in oil-brain/forward.csv.
2. ~~CFTC COT signals~~ done (study 8): FAIL. Hosts publicreporting.cftc.gov and www.cftc.gov are
   allowed (2026-11-24); refresh with fetch_cot.py.
3. ~~Diversified commodity trend + carry~~ done (study 6): FAIL, whipsaw 2014-2019.
4. ~~Extreme-day fades, Brent-WTI, crack spread~~ done (study 7): FAIL.
5. ~~Energy equities: XLE/XOP vs oil (beta-hedged residual momentum), daily~~ done 2026-11-28 (smallwins/energy_residual.py): FAIL.
6. ~~OPEC cut drift~~ untestable (too few events); ~~gas storage report~~ done (study 10): FAIL.
7. ~~Check momentum candidates for crash dependence~~ done (study 3): crash-driven.
8. ~~EIA 10:30 Wednesday reaction~~ done (study 4); ~~EIA-day intraday momentum~~ done (study 5).
9. ~~Basis-momentum on USO/USL~~ done (study 5): positive, not significant.

**Rules tried so far: 482** (+14 credit stress 2026-12-22, +14 dollar breakout 2026-12-21, +14 yield shock 2026-12-20, +14 VIX term structure 2026-12-19, +14 pairs spread 2026-12-18, +14 extreme-week reversal 2026-12-17, +14 volume spike 2026-12-16, +14 lead-lag 2026-12-15, +14 52-week high/low 2026-12-14, +14 lunar 2026-12-13, +14 opex week 2026-12-12, +14 jobs day 2026-12-11, +14 Turnaround Tuesday 2026-12-10, +14 crypto weekday 2026-12-07, +28 NR4/NR7 breakout 2026-12-06, +35 weekday 2026-12-05, +8 loser bounce 2026-12-04, +14 gap follow 2026-12-03, +14 gap fade 2026-12-03, +9 fear spike 2026-12-02, +60 energy residual 2026-11-28, +24 turn of month 2026-11-29, +14 pre-holiday 2026-11-30, +6 roll window 2026-12-01) (oil brain; the tournament adds ~2,930) (study 1: 9, study 2: 14, study 4: 4, study 5: 9, study 6: 4,
study 7: 7, study 8: 5, study 9: 2, study 10: 3, study 11: 6, study 12: 7, study 13: 4; study 3 re-scored old rules). At this count, a couple of t = 2 results are expected by chance alone.

## 2026-11-25 Oil DCA study (dca/dca_study.py, dca/dca_neighbours.py, notes in dca/RESEARCH_NOTES.md)
Asked by the user: plain DCA into oil vs DCA with entry conditions and exits. Pre-registered, 150 systems
(10 entries x 5 exits x USO/XLE/BNO), $100 a week, idle cash at 0%, 5 bp a side.
- Plain DCA money multiple (final / added): USO 0.85 (2006-13), 0.95 (2014-19), 2.26 (2020-26); XLE 1.50 / 0.96 / 2.07;
  BNO 1.22 (2010-13) / 1.14 / 2.53. Account drawdowns -21% to -74%. Result depends on the start date.
- 4 of 147 variants beat plain DCA in both OOS and HOLDOUT; 1 passed the 200-run placebo (USO RSI14<35 + take profit
  +50%, p 0.01). Neighbour check (25 RSI x take-profit settings, 1000-run placebo): only 24% of USO neighbours beat
  plain DCA, median p 0.34; the survivor itself has p 0.027 on 1000 runs. VERDICT: luck. No timing rule beats plain DCA.
- Literature agrees: ~7,800 technical rules on WTI/USO 2006-15 failed out of sample (Psaradellis et al. 2016);
  backwardation/inventory signals are the best-supported but mostly cross-sectional; stop-losses only help in
  trending markets (Kaminski & Lo 2014); take-profits have no support.
- Next (from the notes): test plain DCA in XLE vs USO with dividends, a true 2nd-month backwardation gate from
  futures-chain data, a T-bill baseline, and Exness USOIL swaps as a cost range.

## 2026-11-25 Small wins, many trades (smallwins/smallwins.py, smallwins/neighbours.py)
Asked by the user: small frequent wins rather than big ones. 8 short-term setups (IBS dip, RSI(2) dip, 3 down
closes, Bollinger, overnight hold, IBS + small ATR target; each also mirrored short) x 9 markets = 144 systems,
entry at the close, 5 bp a side, placebo gate.
- OIL: every oil setup FAILS (USO/BNO/XLE/XOP). Win rates 50-72% but the losses are bigger than the wins
  (e.g. USO IBS + small target: wins 71% of trades yet loses 18 bp a trade). Small wins in oil = a trap.
- Stock indexes: 5 pass the placebo (QQQ IBS dip, SPY IBS dip, SPY RSI2 dip, SPY RSI2 + trend, SPY below Bollinger).
  Neighbour check at 2x cost, with IWM and DIA as unseen markets: ONLY QQQ IBS dip holds (73% of 15 settings);
  SPY 13%, IWM 0%, DIA 0%. So it is likely a QQQ/tech effect of 2014-2026, not a universal law.
- QQQ IBS dip: ~34 trades a year, 65% wins, +31 bp a trade net (t 3.4). Entry at the next open halves it
  (+16 bp, t 2.1): it must be placed just before the close.
- Registered as a forward paper sleeve: smallwins/ibs_live.py (QQQ_IBS $2,000; SPY as a comparison sleeve).

## 2026-11-25 Candle brain (candles/CANDLES.md, candles/candle_study.py)
1,248 systems (26 named patterns x 4 holds x 12 markets, next-open entry). 3 passed the per-test bar; with the
family-wise luck bar (~t 4.0) only QQQ bullish harami (t 4.24, 34 events); its neighbour check FAILED (39%).
Engulfing patterns point the WRONG way in 11/12 markets; doji/hammer/stars = myths; wicks alone predict nothing.
The only candle feature with real support is close location (IBS) in US stock indexes (already a paper sleeve).
Oil: no candle edge. Full brain + rules for the bot: candles/CANDLES.md. Mistake log: MISTAKES.md.

## 2026-11-25 IBS on Exness USTEC-style candles (smallwins/ibs_ustec.py)
Candles rebuilt from NQ=F; Exness-style costs (1 bp spread a side + 1.7 bp swap a night).
- NQ futures daily 2000-2026: IS +22 bp (t 2.1), OOS +28 bp (t 2.6), HOLDOUT +41 bp (t 3.0); post-2014 +36 bp a trade,
  t 3.9, 64% wins, placebo p 0.000 -> PASSES on the CFD's underlying price, net of CFD costs.
- Last 2.4 years (1h data): US-session candle on the USTEC price +36 bp (t 1.4) = QQQ +35 bp (t 1.3): same result,
  too few trades to be significant. Exness's own UTC-midnight daily candle is weaker: +19 bp (t 0.7).
- Lesson: read the IBS on the US-SESSION candle (QQQ, or USTEC's 6:30 pm-1:00 am Abu Dhabi part), not on the
  Exness midnight candle, and trade USTEC just before the US close.

## 2026-11-25 IBS improvement study (smallwins/ibs_improve.py): 80 variants, chosen on 2000-2013 only
- The 3 versions chosen on 2000-13 (not-in-crash filter, down-day filter, wide-range + close>prior high) all
  FAILED to beat the plain rule on 2014-26 / NQ futures. The plain rule stays.
- Robust in BOTH periods: a 2 x ATR stop-loss makes it WORSE (MAR 10.8 -> 7.0 and 13.8 -> 8.5 on NQ), and
  volatility-scaled size (min(1, 1% / ATR%)) cuts drawdowns (-35% -> -7% in 2000-13; -19% -> -14% after) and the
  worst trade (-8.2% -> -5.5% of the sleeve), at the price of less total profit.
- "Exit at the first up close" was worse in 2000-13 but best after 2014 (71% wins): inconsistent, hypothesis only.
- New forward-only comparison sleeves in ibs_live.py: QQQ_IBS_VOLSIZED and QQQ_IBS_UPCLOSE (main sleeve unchanged).
- Replay check 2025-01 -> now: QQQ_IBS +14.6% (31 trades, 19 wins), VOLSIZED +7.9%, UPCLOSE +8.8%, SPY -3.2%.

## 2026-11-25 BTC wicks / "John Wick" candle (candles/btc_wicks.py + btc_wicks2.py): 276 systems, 0 pass
John Wick, sweep, SFP, Turtle Soup, trend-filtered, liquidation wicks, pin bars, confirmed sweeps; long/short;
D1 2014-2026, H4/H1 2024-2026; 10 bp a side. Best t 1.4 vs luck bar ~3.5. Shorting upper wicks loses (BTC momentum);
hourly is eaten by costs. The BTC edge remains the long-only 20-day breakout. Details: candles/CANDLES.md section 4b.

## 2026-11-25 All 61 TA-Lib candlestick patterns (candles/talib_study.py): 5,856 systems, 0 pass
Luck bar t 4.56 (1,988 judged systems). "Right in >= 9/12 markets": 18 groups vs ~13 by luck (noise); "wrong in
>= 9/12": 27 vs ~17 by luck. Engulfing wrong-way replicated (own code + TA-Lib); Three Outside worst. Table of all
61 in candles/CANDLES.md section 4c. Running total of candle systems tested: 1,248 + 276 BTC + 5,856 = 7,380.

## 2026-11-25 WIDE candle test (candles/wide_study.py): 51 markets, daily+weekly, 65 signals, 5 contexts
2,550 pooled combinations (events averaged by date across markets). 0 pass; best t 2.8 < the ~3.4 expected from luck
for 1,653 judged combos. Context and weekly candles add nothing. IBS low in an uptrend (3 days) +7 bp, stable in all
periods, 70% of markets, t 2.6 — real but tiny. Candle tests so far: ~9,930 combinations.

## 2026-11-25 morning research run (13:39 UTC)
- MISTAKES C4 fixed: smallwins.py placebo seeds are now fixed integers; two runs give identical results. With the new
  seeds 7 setups pass the placebo (was 5): the two new ones (3 down closes on SPY/QQQ, p 0.005) were sitting near the
  0.01 line. Their neighbour check (smallwins/down_neighbours.py) FAILS: 0-22% of 9 settings on SPY/QQQ/IWM/DIA.
- OIL, EIA report hour on USO 1h bars (candles/eia_hour.py; 146 Wednesdays, 2023-12 -> 2026-11): continuation,
  fade, big-move versions and the inventory-surprise rule all FAIL (best t 0.2); no edge after the release hour.
- IBS by weekday (smallwins/ibs_weekday.py, ONE pre-registered hypothesis from the literature): QQQ IBS trades
  entered on a MONDAY close beat the rest in both periods (2000-13: +74 vs +23 bp; 2014-26: +48 vs +28 bp), Monday
  t 2.2 and 2.3 -> HOLDS. A sizing hint only (no new sleeve). Not pre-registered, observation only: Thursday entries
  were the weakest in both periods (+10 / +5 bp).

## 2026-11-26 morning research run (13:39 UTC, Thanksgiving)
- Small-trade MOMENTUM, the reverse-sign test (smallwins/momentum_small.py): 5 strength/weakness signals x long/short x
  holds 1/3/5 x 9 markets (oil, metals, BTC, ETH) = 270 systems, luck bar t 4.12: 0 pass. Oil: nothing. Crypto:
  buying strength (RSI2 > 90, 20-day breakout) made money in ETH/BTC in every period (best t 2.8) — consistent with
  crypto momentum research, but not proven; raw returns include crypto's own drift.
- DEFLATED SHARPE (Bailey & Lopez de Prado 2014) for the live QQQ IBS sleeve (smallwins/deflated_sharpe.py):
  436 trades, Sharpe 0.164 a trade, kurtosis 9.4 (fat tails). DSR 0.77 at N = 144 trials, 0.56 at 1,000, 0.33 at
  10,000 -> FAILS the 0.95 bar. Caveats: the rule came from the literature (not blind search), held in 2000-13 and on
  NQ futures, and the 144 trials are correlated (fewer effective trials). Reading: the edge is PLAUSIBLE, NOT PROVEN.
  It stays a paper/demo sleeve; the forward record decides.

## 2026-11-26 — Day ticket v2: all 200 versions of the ticket rule (live/day_ticket_v2.py)
- 5 stops (0.5-2 ATR, none) x 5 targets (0.5-2 ATR, none) x 8 directions (long, short, coin flip, yesterday, fade,
  trend, IBS, trend-dip), 17 markets pooled, 2006-2026, 5 bp a side. Pre-registered and committed before the run.
- Result: 0 of 200 versions make money in both 2014-19 and 2020+; PASS 0. Best (IBS direction, no stop, no target,
  i.e. open to close) still -6 bp a trade after costs. v1 (stop 0.5 / target 1) is -8 to -12 bp in every direction.
- Why: from the open to the close US stocks/ETFs earn only ~+1 bp a day gross, less than the 10 bp round-trip cost.
  The stop/target size cannot fix that. Lesson: a next-open day trade needs a real direction edge of > 10 bp a day;
  simple rules don't have it. The AI back-run (running) is the only thing left that could add direction skill.

## 2026-11-26 — Day ticket v3: the 200 versions on markets that move a lot (live/day_ticket_v3.py)
- Crypto (BTC, ETH, SOL), leveraged ETFs (TQQQ, SOXL, UPRO, TNA), high-vol stocks (TSLA, AMD, COIN, MSTR, PLTR, SMCI),
  futures (CL, NG, SI). 800 systems, luck bar t >= 4.37. Pre-registered and committed before the run.
- 27 versions are positive in both halves and at 2x cost, all in FUTURES; best t = 3.1; PASS 0 (none near the bar).
- Best lead: FUTURES + IBS direction (buy after a close near the low, sell after a close near the high), stop 0.5 ATR,
  +8.5 bp a trade, t 2.5, 100% of grid neighbours OK. Mostly silver (SI +8.7 bp, t 2.9); oil +5 bp (t 0.9), gas +4 bp
  (t 0.5). A LEAD, not an edge: 800 tries, below the bar. Crypto TREND +14 bp but fails 2x cost and the 2nd half.
- Big movers did not help by themselves: the move is bigger but direction is still a coin flip after costs.

## 2026-11-26 — Unseen-metals check of the futures IBS lead (live/day_ticket_metals.py): FAIL
- Fixed rule (IBS direction, stop 0.5 ATR, out at the close) on gold, copper, platinum, palladium futures, 2014+.
- Pooled +2.7 bp a trade, t 1.64; 1st half -0.1 bp, 2nd half +5.6; negative at 2x cost; random-direction placebo
  p 0.43. Gold -2.2, copper +4.7 (t 2.1), platinum +1.7, palladium +7.1 (all from shorts, noisy).
- Verdict: the silver/futures lead was luck from 800 tries. No paper sleeve. Day tickets stay as they are; the only
  open question is the AI back-run (direction skill).

## 2026-11-26 — Cost check: the user's Exness Standard swap-free account (live/day_ticket_costs.py)
- Standard = no commission, cost is the spread; swap-free and same-day trades = no swap. Re-scored all 1,000 versions
  at a round trip of 0, 2, 5 and 10 bp (luck bar t >= 4.42 for 1,000).
- Ticket markets (v2), futures, leveraged ETFs, high-vol stocks: NONE clears the bar even at ZERO cost. Their losses
  are a direction problem, not a cost problem.
- CRYPTO clears it: TREND direction (long above the 50-day average, short below), stop 0.5 ATR, no target, out at
  the UTC day close: +34 bp a day gross, t 7.4; 12 versions clear at 0 cost, 2 still at 10 bp. Per coin: BTC +31 bp
  (t 7.1), ETH +33 (t 5.2), SOL +28 (t 2.7); both halves positive (+44 / +24, shrinking); beats random direction
  (p 0.000). BUT always-long with the same 0.5 ATR stop makes +29 bp: most of it is the tight stop on a trending,
  rising market, not the direction call.
- Caveats: found after 1,000+ tries and after the cost assumption changed; needs real Exness BTCUSD spread and
  stop slippage in fast moves. Next: a forward paper test only.

## 2026-11-26 — What helps the BTC trend day trade? (live/btc_trend_improve.py, 9 variants, Exness costs)
- Base (BTC, trend 50d, stop 0.5 ATR, out at the UTC close): 2014-21 +0.40%/day, worst drop -41%; 2022+ +0.12%/day,
  +42%/yr, worst drop -41%, Sharpe 1.0.
- HELPS (better return/drop in both periods, Sharpe not lower recently): VOL SIZING (size = min(1, 2%/ATR%)):
  2022+ worst drop -20% (was -41%), Sharpe 1.4, +37%/yr; and BTC+ETH 50/50: 2022+ +57%/yr, drop -32%, Sharpe 1.2.
- Did NOT help: long only, fewer shorts, skipping weekends, stop 0.75, trend 20d/100d. Stop 0.35 was better recently
  but worse early. Neighbours (stop 0.35-0.75, trend 20-100d) all stay positive: the base is not a knife-edge.
- First fix recorded (1 bug, no effect on the rule): the last, still-open day was NaN -> dropped. (A pre-run smoke test
  would have caught it: E7.)

## 2026-11-26 — Honest optimisation of the crypto trend day trade (live/crypto_trend_opt.py, 72 settings)
- Grid: coins (BTC / +ETH / +SOL) x signal (SMA50 / 4-trend ensemble) x stop (0.35/0.5/0.75 ATR) x size (full/vol)
  x candle confirm (close location). Walk-forward: each year picks the best Sharpe on earlier data only.
- 2018-2026 out of sample: walk-forward +41%/yr, drop -15%, Sharpe 1.9 > base (BTC full size: +103%/yr, drop -41%,
  Sharpe 1.6) on risk, BUT the simple FIXED "vol-sized BTC+ETH, SMA50, stop 0.5" did better: +60%/yr, drop -15%,
  Sharpe 2.1. 2022+: fixed Sharpe 1.6, walk-forward 1.5, base 1.0.
- Every walk-forward pick used vol sizing, stop 0.35 and NO candle filter: vol sizing and diversifying are robust;
  the close-location candle confirm never helped; ensemble vs SMA50 flips (no real difference).
- Deflated Sharpe of the full-sample best = 1.00 even at N = 1,100 (daily Sharpe ~2.6 over ~11 years).
- Lesson: re-optimising adds nothing over a simple fixed rule chosen for reasons (vol sizing + 2 coins). Keep it simple.
- Open risks: backtest stops fill at the stop + 2 bp; real crypto crashes can slip far more; Yahoo prices are not
  Exness's BTCUSD/ETHUSD feed; the edge has shrunk since 2021. Needs a forward demo record.

## 2026-11-26 — Crypto: ATR length, and "buy low, sell fast, many times" (live/crypto_atr_scalp.py)
- A) ATR 7 / 14 / 30 days barely matters (Sharpe within ~0.1). A TIGHTER stop, 0.35 ATR, was a bit better in both
  periods at every ATR length (2022+ Sharpe 1.80 vs 1.59 at 0.5; drop -15% either way), and every walk-forward pick
  chose it. Small gain; a tighter stop is hit more often, so real slippage costs more. Candidate, not a must.
- B) Dip-buy scalp grid on hourly bars (2 years, 36 versions, buy at open - x ATR, sell at + y ATR, re-buy many
  times): 0 of 36 make money; the MORE trades a day, the WORSE (1.2 trades/day: -0.23 to -0.36%/day). Best = rare
  trades, uptrend only, ~0%/day. Same days, trend day trade: BTC +0.07%/day, ETH +0.13%/day.
- Lesson: in crypto, buying dips and selling fast fights the trend and pays the spread on every trade. Fewer,
  trend-following trades win (matches E3: crypto trends, it doesn't mean-revert).

## 2026-11-26 — 15 classic indicators on the crypto trend day trade (live/crypto_indicators.py): none helps
- Base BTC+ETH SMA50, stop 0.5, vol sized: Sharpe 3.17 (2014-21) / 1.67 (2022+).
- Direction swaps (MACD, 20d range, +DI/-DI, Heikin-Ashi, EMA20/50, RSI>50, ROC20): none better in both periods;
  DI and RSI>50 are about equal (same idea: trend), MACD/EMA/ROC/Heikin-Ashi worse recently.
- Filters (ADX>20/25, RSI not stretched, volume up, Bollinger width up, MACD agrees, near SMA50, no shock day): every
  one cuts return more than risk; none helps. Skipping days throws away the big trend days that pay for the rule.
- Reading: the plain 50-day trend is already the useful part; extra indicators repeat it or remove good days.

## 2026-11-26 — Crypto trend DEMO ticket started (live/crypto_trend_ticket.py)
- Frozen rule: BTCUSD + ETHUSD, half the balance each, direction = yesterday's close vs SMA50, entry at the UTC open,
  stop 0.5 ATR (0.35 ATR logged as a shadow), size x min(1, 2%/ATR%), close at midnight UTC. Paper P&L with Exness
  Standard costs. Ticket every day at 00:11 UTC (4:11 am Abu Dhabi); AI verdict for the next day logged at 18:07 UTC.
- AI check pre-registered in the script: after >= 60 coin-days, agree-days vs disagree-days, shuffle p < 0.05 and a
  higher Sharpe from skipping disagree-days, or the AI stays unused.

## 2026-11-26 — Risk fixes for the crypto demo ticket (live/crypto_risk_fixes.py)
- Stop slippage stress (2/10/25/50 bp): 2022+ Sharpe 1.59 / 1.32 / 0.84 / 0.07. The edge survives normal slippage but
  is gone if every stop slips 0.5%. -> measure the real demo fills.
- Half size (1% vol): worst drop halves (-8% 2022+), same Sharpe, half the profit (needs ~$6,800 for 0.01 lot BTC).
- Drawdown brake (half size while > 10% below peak): does NOT help (worse recent Sharpe). Not used.
- Kill switch added to crypto_trend_ticket.py score: stop and review if the demo is > 15% below its peak, or after
  60 coin-days the average day is below 0.

## 2026-11-27 — Overnight hold, close to next open, swap-free (smallwins/overnight.py, 30 systems): 0 PASS
- Idea: most index returns come overnight (Kelly & Clark 2011; Lou, Polk & Skouras 2019); the user's swap-free
  account pays no financing, so a nightly hold costs only the spread. Luck bar t >= 3.59 for 30.
- OIL: no. USO, XLE, XOM, CVX lose overnight in every version (USO -3 to +0 bp a night, XOM -8 to -12 bp).
- Leads (positive in both periods and at 2x cost, 100% of neighbours, but below the bar): QQQ above its 200-day
  average +4.2 bp a night (t 3.2, win 57%); SPY after a weak close +5.4 bp (t 2.7); QQQ after a weak close +5.5 bp
  (t 2.2); GLD every night +3.2 bp (t 2.3). Small, frequent wins with a positive average, not yet proven.
- Note: IWM was charged the 10 bp stock-CFD spread (no US2000 mapping in costs.py); its losses are mostly that cost.
- Next: the QQQ/SPY overnight leads overlap the QQQ IBS sleeve (weak close, entry at the close); a combined forward
  check is the honest next step, not more searching.

## 2026-11-28 — Energy stocks vs oil, beta-hedged residual (smallwins/energy_residual.py, 60 systems): 0 PASS
Idea queue 5. XOM, CVX, COP, OXY, XLE, XOP hedged with USO (60-day past-only beta). 1-day and 5-day residual reversal
(hold 1 or 3 days) and 20-day residual momentum (hold 5), both sides; costs = stock CFD 10 bp + beta x USOIL 5 bp.
Luck bar t >= 3.76 for 60. Best: COP 1-day reversal long, +43 bp a trade post-2014 but t 1.16 (7 trades a year);
only 2 of 60 cleared the basic period/cost gates, none came near the bar. Pattern: buying the stock after it LAGS oil
(long residual) is mostly positive since 2020 but lost in 2014-19, so it is not stable. Shorting after it runs ahead,
and residual momentum, do nothing. Verdict: FAIL, no paper sleeve. Rules tried: 134.

## 2026-11-29 — Turn of the month (smallwins/turn_of_month.py, 24 systems): 0 PASS, one lead
Academic idea (Lakonishok & Smidt 1988; McConnell & Xu 2008): returns bunch in the last day + first 3 days of a month.
8 markets x 3 windows, long, Exness spread, swap-free. Luck bar t >= 3.53 for 24.
- Lead: GLD first 3 trading days of the month: +46 bp a trade post-2014 (OOS +32, HOLDOUT +59, win 56%), t 3.26:
  close to but BELOW the bar, and it lost before 2014 (-0.6 bp), so it is not stable. Not a sleeve; re-check in 2027.
- BTC: +215 bp per 4-day window (t 2.6) but BTC's normal 4-day drift is large too; fails the bar.
- US indexes: positive (+22 to +31 bp, t 1.4-1.9) as the papers say, but too weak at this sample size.
- The LAST day of the month is NOT good any more: negative in 7 of 8 markets since 2014 (opposite of the 1980s papers).
- Oil (USO, XLE): nothing. Rules tried: 158.

## 2026-11-30 — Pre-holiday effect (smallwins/pre_holiday.py, 14 systems): 0 PASS
Academic idea (Ariel 1990; Lakonishok & Smidt 1988): stocks rise on the day before a market holiday. Holidays found from
SPY's missing weekdays (121 since 2014). 7 markets x 2 windows, long, Exness spread. Luck bar t >= 3.38 for 14.
Mostly positive, as the papers say, but small: SPY day-before +10 bp (t 1.5), USO +24 bp (t 1.3).
GLD again the best (+30 bp over the day before + after, t 2.27; day before alone +16 bp, t 2.14), far below the bar.
Gold showed up in both calendar studies (turn of month, pre-holiday); a "gold calendar" idea could be tested ONCE,
pre-registered, on fresh data only (e.g. 2027 forward), not by re-mining these windows. Rules tried: 172.

## 2026-12-01 — Oil roll window (smallwins/roll_window.py, 6 systems): 0 PASS
Academic idea (Mou 2010 "front-running the Goldman roll"; Bessembinder et al. 2016): index funds roll front-month crude on
business days 5-9, so the front contract should lag later months then. Tested USO alone (short pre-roll / roll, long after)
and the spread long USL / short USO, by trading day of the month. Luck bar t >= 3.14 for 6.
- USO alone: nothing. Short in the roll days made money 2014-19 (+74 bp) but lost 2020+ (-106 bp): flips sign.
- Spread long USL / short USO during days +5..+9: the expected sign in ALL three periods (IS +9, OOS +31, HOLDOUT +24 bp
  after 10 bp cost), t 1.43, win 52%. The roll pressure is real but small and noisy; far below the bar, and USL is not
  on Exness (would need UKOIL/USOIL or futures calendar spreads). Not a sleeve.
- Rules tried: 178.

## 2026-12-02 — Fear-index spike rebound (smallwins/fear_spike.py, 9 systems): 0 PASS
Academic idea (Whaley 2000; Copeland & Copeland 1999; Giot 2005): when the fear gauge jumps >= 15% in a day, buy the
market at the close and hold 1/3/5 days. Pairs: OVX -> USO, VIX -> SPY, VIX -> QQQ. Luck bar t >= 3.26 for 9.
- Oil: OVX spikes are followed by MORE falling (3-day hold -162 bp post-2014, worst trade -30%). Buying oil fear fails,
  again (matches the standing note: "buy the dip" in oil fails in every test here).
- Stocks: VIX spike -> QQQ next day +26 bp (OOS +10, HOLDOUT +39, win 55%), t 1.53, ~11 trades a year: the bounce
  exists but is weak; holding longer than a day loses (often the start of a bigger fall). Far below the bar. No sleeve.
- Rules tried: 187.

## 2026-12-03 — Opening-gap fade (smallwins/gap_fade.py, 14 systems): 0 PASS
Academic idea (Berkman et al. 2012; Branch & Ma 2012; Lou, Polk & Skouras 2019) and LORE "gaps get filled": when the
open gaps >= 0.3 ATR away from the last close, trade against the gap at the open and exit at the close (same day, no swap).
7 markets (USO, XLE, GLD, SLV, SPY, QQQ, IWM) x 2 sides, Exness spread. Luck bar t >= 3.38 for 14.
- "Gaps get filled" is FALSE here: 12 of 14 lose after costs post-2014, many trades (40-80 a year each).
- Fading the gap LOSES most in oil and metals: USO down-gap -12 bp (t -2.0), SLV -11 bp (t -2.5), GLD -6 bp (t -2.5);
  SPY up-gap -6 bp (t -2.1). Gaps tend to CONTINUE through the day, not reverse (fits the trend nature of oil/metals, E3).
- Only QQQ down-gap (buy the gap-down) is slightly positive (+1 bp), nothing.
- Gap CONTINUATION is the mirror idea; it must NOT be re-mined from this run. It may be tested once, pre-registered,
  on fresh 2027 data only. Rules tried: 201.

## 2026-12-03 — Opening-gap CONTINUATION (smallwins/gap_follow.py, 14 systems, user request): 0 PASS
The mirror of the gap fade, chosen after seeing that run (data snooping), so the luck bar counts both: t >= 3.57 for 28.
Trade WITH the gap at the open (gap up -> long, gap down -> short), exit at the close; same 7 markets, Exness spread.
- Nothing works. The fade lost, but following the gap barely beats zero BEFORE costs, and the spread eats it:
  only SPY gap-up long passes the basic gates (+2.8 bp a trade, t 1.0, 66 a year); GLD gap-down short +3.9 bp (t 1.65).
- Oil: USO gap-up long -8.6 bp, gap-down short +2.6 bp (t 0.4). No edge either way in oil gaps.
- Lesson: when BOTH a rule and its mirror lose after costs, the price move is too small for the spread (no edge, just cost).
- Rules tried: 215.

## 2026-12-22 — Credit stress breakouts (smallwins/credit_stress.py, 14 systems): 0 PASS

- Idea (ACADEMIC: Gilchrist & Zakrajsek 2012; LORE "credit leads equities"): HYG/IEF ratio at a new 20-day low
  (stress) or high (easing) -> hold 5 days, 7 markets x 2 = 14 systems, seed 151, luck bar t >= 3.38.
- Best: QQQ long after credit STRESS +81 bp a trade post-2014 (t 2.78, 64% wins, 118 trades; OOS +65, holdout +98);
  SPY long after stress +54 bp (t 2.15). Neither reaches the 3.38 bar. Oil: nothing (USO long after stress loses).
- OURS: fifth study in a row where buying US indexes after fear (bad week, VIX inversion, yield drop, credit stress)
  is the best row but no single signal passes. A pre-registered COMBINED "fear score" test is the next logical step.

## 2026-12-21 — Dollar breakout days, oil first (smallwins/dollar_breakout.py, 14 systems): 0 PASS, nothing close
- Idea (ACADEMIC: Lustig, Roussanov & Verdelhan 2011; commodity-dollar link): dollar index at a new 20-day high / low
  -> trade each market 5 days. Luck bar t >= 3.38, 2x cost, placebo seed 150.
- Oil: no link. USO after a dollar breakout up was short in-sample, worked 2014-19, flipped 2020+. "Strong dollar =
  weak oil" is not a tradeable 5-day signal here (OURS).
- Best: SPY after a dollar high +22 bp t 1.32; GLD +20 bp t 1.11. Noise.
- Verdict: 0 PASS. Results csv: smallwins/dollar_breakout_results.csv.

## 2026-12-20 — Bond-yield shock days, oil first (smallwins/yield_shock.py, 14 systems): 0 PASS
- Idea (ACADEMIC: Erb & Harvey 2013 gold vs rates; bond-stock links): 10y yield daily change beyond 2 sd of the last
  60 days -> trade 5 days. Luck bar t >= 3.38, 2x cost, placebo seed 149.
- Oil: nothing (USO after a yield spike +18 bp t 0.28; after a yield drop it loses since 2014).
- Best: QQQ after a big yield DROP +74 bp per trade, 67% wins, t 1.95; SPY +49 bp t 1.42; GLD +40 bp t 1.33. Weak.
- Verdict: 0 PASS. Not a new sleeve. Results csv: smallwins/yield_shock_results.csv.

## 2026-12-19 — VIX term structure, oil first (smallwins/vix_term.py, 14 systems): 0 PASS, one lead
- Idea (ACADEMIC: Johnson 2017): VIX/VIX3M > 1 (inverted, stress) or < 0.80 (deep calm) -> trade 5 days.
  Luck bar t >= 3.38, 2x cost, placebo seed 148. (^VIX3M starts 2006-07, not 2007 as the docstring guessed: IS 2006-2013.)
- Oil: USO after stress was SHORT in-sample; post-2014 +116 bp but t 1.09, worst -30%. No oil edge.
- Lead (OURS): buy QQQ when the VIX curve inverts: +114 bp per 5-day trade net, 62% wins, t 2.38 (< 3.38);
  SPY +79 bp t 1.71, IWM +73 bp t 1.34. Same story as the bad-week and IBS leads: index dips after fear pay, not proven alone.
- Deep-calm (C) signals: nothing.
- Verdict: 0 PASS. Not a new sleeve. Results csv: smallwins/vix_term_results.csv.

## 2026-12-18 — Pairs spread stretch, oil first (smallwins/pairs_revert.py, 14 systems): 0 PASS, one lead
- Idea (ACADEMIC: Gatev, Goetzmann & Rouwenhorst 2006): when a pair's log spread is > 2 sd from its 20-day mean, trade
  the two legs for 5 days. Cost = both legs' spreads. Luck bar t >= 3.38, 2x cost, placebo seed 147.
- Oil: USO/XLE mean reversion was positive both periods (+66 bp when USO is cheap vs XLE, t 1.31) but weak;
  USO/SPY and XLE/SPY lose. No oil edge.
- Lead (OURS): QQQ cheap vs IWM -> long QQQ / short IWM 5 days: +57 bp net, 61% wins, t 2.47 (< 3.38). Not proven.
- Index pairs SPY/IWM and QQQ/IWM "rich" signals lost: stretched index spreads often keep going.
- Verdict: 0 PASS. Not a new sleeve. Results csv: smallwins/pairs_revert_results.csv.

## 2026-12-17 — Extreme-week reversal, oil first (smallwins/weekly_reversal.py, 14 systems): 0 PASS, one lead
- Idea (ACADEMIC: Lehmann 1990, Lo & MacKinlay 1990): after a week in the 10% tail of the last 52 weeks, trade the next week.
- Luck bar t >= 3.38 (14 systems), 2x cost, placebo seed 146. Results csv: smallwins/weekly_reversal_results.csv.
- Oil: USO buy-after-bad-week was SHORT in-sample (oil keeps falling); post-2014 +94 bp a week but t 1.08, worst -32%. No edge.
- Lead (OURS): SPY buy after a bad week +98 bp a week net, 65% wins, positive 2014-19 and 2020+, t 2.51 (< 3.38).
  QQQ same +93 bp t 2.06, IWM +75 bp t 1.60. Index "buy the bad week" agrees with the QQQ IBS dip edge; not proven alone.
- Verdict: 0 PASS. Not a new sleeve.

## 2026-12-16 — High-volume days, oil first (smallwins/volume_spike.py, 14 systems): 0 PASS
ACADEMIC idea (Gervais, Kaniel & Mingelgrin 2001): unusually high volume is followed by higher prices. Signal = volume >
2x its 20-day average on an up day (U) or a down day (D); hold 5 days; side from IS; luck bar 3.38; seed 145.
- Oil: USO high-volume DOWN day -> keep shorting: +180 bp a 5-day trade (t 1.64, 69% wins, OOS and HOLDOUT > 0) but
  worst -27% and only 59 trades; oil momentum again (E3), not significant. XLE nothing.
- Stocks: SPY high-volume down day -> buy +77 bp (t 1.97, 64% wins) = "buy the panic" in indexes, as before; too weak.
- Verdict: no edge passes. Volume spikes add nothing the lab's IBS/dip and trend rules don't already capture (OURS).

## 2026-12-15 — Cross-market lead-lag, oil first (smallwins/lead_lag.py, 14 systems): 0 PASS
ACADEMIC idea (Driesprong et al. 2008; Hong, Torous & Valkanov 2007): one market's big move predicts another's next day.
Signal: leader's day move beyond 1 sd (60-day); trade the follower close->close next day, follow/fade side from IS;
pairs dollar->USO, SPY->USO, XLE->USO, USO->XLE, USO->SPY, TLT->SPY, GLD->SLV, up and down moves; seed 144.
- Oil: nothing. The dollar, SPY and XLE moves do not predict USO's next day (all |t| < 1 except XLE-down fade, which
  LOST -25 bp, t -2.04). USO's moves do not predict XLE or SPY.
- Best: TLT up-day -> SPY follows +6 bp (t 1.17, OOS and HOLDOUT both > 0), far below the 3.38 bar.
- Verdict: daily lead-lag between these liquid markets is gone (prices adjust the same day) (OURS).

## 2026-12-14 — 52-week high / low, oil first (smallwins/high52.py, 14 systems): 0 PASS, one lead
ACADEMIC idea (George & Hwang 2004): prices at a new 52-week high keep rising. Signal = new 252-day closing high (H) or
low (L); hold 5 days; one trade at a time; side from IS; luck bar 3.38; seed 143.
- Oil: USO new-LOW short +259 bp a trade (t 1.48, OOS and HOLDOUT both > 0) but only 39 trades and worst -32%:
  shorting oil at new lows kept working (momentum, E3), not significant. USO new-high short lost; XLE nothing.
- Lead: SLV new-high LONG +264 bp a 5-day trade (t 2.59, 36 trades), but OOS only +10 bp, below the 3.38 bar.
- SPY/QQQ new highs: small positive (+14/+22 bp, t 1.67/1.54), consistent with the paper but too weak to trade.
- Verdict: no edge passes. New highs are not a sell signal; new lows in oil are not a buy signal (OURS).

## 2026-12-13 — Lunar cycle (new moon vs full moon), oil first (smallwins/lunar.py, 14 systems): 0 PASS
ACADEMIC idea (Dichev & Janes 2003; Yuan, Zheng & Zhu 2006): returns are higher around the new moon than the full moon.
Tested (N) hold the ~10 trading days within 7.4 days of each new moon and (D) the day nearest the new moon; seed 142.
- Oil: USO new-moon half LOST (-71 bp a trade post-2014); USO new-moon day short +31 bp (t 1.84). Nothing passes.
- Stocks: SPY/QQQ new-moon half +50/+63 bp (t 2.04/2.03), but the FULL-moon half earned just as much (+54/+79 bp):
  it is plain upward drift, not the moon (OURS). Luck bar 3.38 not reached.
- Verdict: no moon effect. Ignore lunar timing.

## 2026-12-12 — Option-expiration week, oil first (smallwins/opex_week.py, 14 systems): 0 PASS
ACADEMIC idea (Stivers & Sun 2013): stocks rise in the week ending on the monthly option expiry (3rd Friday).
Tested (W) hold the 5 days into expiry and (F) the expiry Friday only; side from IS; luck bar t >= 3.38; seed 141.
- Oil: USO W short +9 bp (t 0.19), USO F long +3 bp; XLE both negative post-2014. Nothing in oil.
- Stocks: the opex week worked 2014-19 (SPY +49 bp, QQQ +60 bp, IWM +42 bp a week) and then FLIPPED 2020+
  (SPY -37, QQQ -25, IWM -66 bp): the published effect has faded since 2013 (OURS).
- Best: QQQ expiry-Friday SHORT +17 bp (t 1.68, OOS and HOLDOUT both > 0), far below the bar. The week AFTER
  expiry did better than opex week on SPY/QQQ (+36/+51 bp), the opposite of the paper.
- Verdict: no edge. Do not trade expiry weeks.

## 2026-12-11 — Jobs-report (NFP) day, oil first (smallwins/jobs_day.py, 14 systems): 0 PASS

Hold one day on the first Friday of the month (jobs-report day, an approximation) or the day before; side from
pre-2014 data; 7 markets; Exness spreads; luck bar 3.38. Nothing passes; the best t is 1.4 (XLE long on jobs day,
+20 bp). Ordinary second Fridays did about as well as jobs days (USO +16 vs +21 bp, XLE +25 vs +20 bp), so there is no
announcement-day premium here (Savor & Wilson 2013 measured a broad set of announcements on the whole stock market;
in these ETFs on CFD spreads it is not tradeable). Verdict: no trade.

## 2026-12-10 — Turnaround Tuesday, oil first (smallwins/turnaround_tuesday.py, 14 systems): 0 PASS, one lead

Buy at Monday's close after a DOWN Monday (A) or a down Friday + Monday (B), sell at Tuesday's close; long only;
7 markets; Exness spreads; luck bar for 14 (t 3.38). Nothing passes. Oil (USO) loses after 2020 (-27 bp a trade).
LEAD: US indexes bounce every period -- SPY A +22 bp a trade (t 2.85, win 56%, ~25 trades a year), SPY B +35 bp
(t 2.72), QQQ A +24 bp (t 2.66), QQQ B +34 bp (t 2.51); positive in-sample, 2014-19 AND 2020+, at 2x cost too.
Matches Abraham & Ikenberry 1994 (ACADEMIC) and our QQQ IBS Monday effect (OURS). Still below the luck bar, and SPY/QQQ
are almost the same market, so this is ONE lead, not four. Verdict: no new sleeve; watch it as a sizing hint for the
QQQ IBS sleeve (a down Monday is a good day to be long), not a trade on its own.

## 2026-12-07 — Day-of-week effect in crypto (smallwins/crypto_weekday.py, 14 systems): 0 PASS

BTC and ETH, hold one UTC day on one weekday, side picked from pre-2019 data only; luck bar for 14 (t 3.38).
Nothing passes. BTC Monday long is the best (+39 bp a day post-2019, positive in OOS and HOLDOUT, t 2.15) -- in line
with Caporale & Plastun 2019, but far below the bar and a single day can lose 16%. The in-sample weekday signs mostly
FLIPPED after 2019 (BTC/ETH Wednesday: short in-sample, then -49/-66 bp as shorts), so crypto weekday effects are
unstable. Verdict: no trade.

## 2026-12-06 — Narrow-range (NR4 / NR7) breakout, oil first (smallwins/nr_breakout.py, 28 systems): 0 PASS

After the narrowest day of the last 4 or 7, buy a break of yesterday's high / sell a break of yesterday's low,
stop at the other side, exit at the close (Crabel 1990 lore). USO XLE GLD SLV SPY QQQ IWM x NR4/NR7 x long/short.
All 28 lose money post-2014 (USO -11 to -24 bp a trade, QQQ short -22 bp, IWM about -25 bp); win rates 31-49%.
Caveat: when a day broke both sides we counted the stop (worst case), which biases results down, but even
IS/OOS/HOLDOUT means before that effect are negative almost everywhere. Verdict: in these markets a quiet day's
breakout tends to fail (fade it rather than follow it?) -- the breakout direction is not an edge. LORE busted.

## 2026-12-05 — Day-of-week effect, oil first (smallwins/weekday.py, 35 systems): 0 PASS

Hold one day (close -> close) on one weekday, side picked from pre-2014 data only. USO XLE GLD SLV SPY QQQ IWM x Mon-Fri;
luck bar for 35 (t about 3.4). No system clears it. Oil (USO, XLE): no weekday works in both OOS and HOLDOUT except
USO Monday short (+11 bp post-2014, t 0.95). Best overall: QQQ Wednesday long +12.8 bp (t 2.43) and QQQ Monday long
+12.2 bp (t 2.14) — consistent with the Monday hint in ibs_weekday.py, but too weak to trade alone. IWM loses every day
(10 bp cost). Verdict: weekday alone is not an edge; at most a sizing hint for the QQQ IBS sleeve.

## 2026-12-04 — Short-term reversal, "buy last week's loser" (smallwins/loser_bounce.py, 8 systems): 0 PASS
Academic idea (Jegadeesh 1990; Lehmann 1990; Da, Liu & Schaumburg 2014: strongest within one industry): every 5 days
buy the worst stock of the past 5 or 20 days (or long worst / short best) and hold 5 days. Universes: 11 big oil &
gas stocks, and the 9 SPDR sectors. Exness stock-CFD spread (10 bp). Luck bar t >= 3.23 for 8.
- "Long loser" makes money (+17 to +32 bp a week post-2014, t 1.2-1.5) but that is mostly the market's own rise:
  the pure reversal test (long loser / short winner) LOSES in all 4 versions (-2 to -10 bp). No reversal edge.
- Energy losers are wild: worst week -61%. Buying the worst oil stock is a hidden crash bet.
- Lesson (again): a long-only "edge" must beat the plain market; check the hedged version. Rules tried: 223.

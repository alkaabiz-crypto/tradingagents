# Can the US500/USTEC DCA plan survive 2008 and 2022? (Dec 1 2026)

Method: daily replay of the exact paper-bot rules (dcad.py), Yahoo daily ^GSPC/^NDX/^DJI/^RUT/^GDAXI/^VIX
(2nd-source check vs SPY/QQQ/DIA/IWM: correlation 0.97-0.98 at lag 0; daily closes, no intraday timezone issue).
Exness Standard swap-free costs, min lots, sized at today's index level. Three intraday path orders
(natural, low-first, high-first) because daily bars hide the order of highs and lows.
Every rule was chosen on 2012-2023 ONLY, then frozen and tested on 1990-2011, 2024-26 and US30/Russell/DAX.

## 1. Crash guards on the 6-bot plan (U+I+T+W+D+V): FAIL
Best guard on 2012-23 (200-day average falling -> no new basket; VIX >= 25 -> no adds; plan pause 60 days after a $300 drop).
Frozen: 1990-2011 worst drop $1,452-3,181; US30 $1,312-4,695; Russell $7,732-13,406; DAX $2,326-3,748.

## 2. Bot selection by 2012-23 results (keep bots positive in all paths with drop <= ~$300 -> I, W, D, V): FAIL
1990-2011 drop $728-1,080, 5-9 losing years of 20.

## 3. I + W + D with ONE order (no adds) and a 3 ATR stop: PASSES home markets, FAILS similar markets
Picked on 2012-23 from a stop x adds grid (tighter stops lose; removing adds cuts the drop from ~$500 to ~$205).
| Era | Profit per year | Worst drop | Losing years | Win rate |
|---|---|---|---|---|
| 2012-2023 (design) | +$60 | $205 | 3 of 12 | 80% |
| 1990-2011 (unseen) | +$29 to +$39 | $509-598 | 7-8 of 20 | 80% |
| 2024-2026 (unseen) | +$221 | $125 | 0 of 3 | 83% |
2008: no trades (all three bots need price above the 200-day average). 2022: -$94. 2000: -$179, 1999: -$214.
Random entry days (same count, same uptrend filter, 40 runs): real beats random 95% (1990-2011) and 100% (2012-23, 2024+).
Similar markets (1990/94-2026): US30 +$12-22/yr drop $909-1,002; DAX +$10-21/yr drop $943-1,065; Russell -$74 to -86/yr drop $3.5-3.7k.
Verdict: survives 2008 and 2022 on US500 with a drop under $700 in every era, but the profit is small (~$30-60 a year in
normal decades) and it does not carry to other indices. Added to paper as SHADOW bots I0, W0, D0 (dca_paper.py,
plan_10k_aed/ledger_survival.json). Not real money. MT5 EA not changed.

## 4. Crash early-warning signals on the 6-bot plan (Dec 1, Hazza: "try more to stop it before the crashes"): FAIL
Data: FRED daily BAA-AAA credit spread (check vs FRED monthly BAA-AAA: corr 1.000), 10y-2y and 10y-3m yield curve,
unemployment (Sahm-style 3-month average vs 12-month low, used only from the 10th of the following month), Fed funds
12-month change (hiking cycle), VIX/VIX3M term structure (Yahoo, only from 2006-07), death cross and drawdown from the 1-year high
on the traded index, plus a plan equity-curve filter (skip new baskets while plan equity is below its 20-basket average).
Every warning is lagged so it is known before the day's decision. When a warning is on: no new baskets and no adds;
"exit" variants also close open baskets at the next open. Breadth was not tested (no free history back to 1990).
426 configurations designed on 2012-2023 (crash.py, crash_design_2012_2023.csv).
Top 3 by design, frozen: 1990-2011 worst drop $951-1,421 (needs < $700); 2022 still -$177 to -$343; US30 $1.2-3.3k,
Russell $3.8-9.4k, DAX $1.3-3.2k. The equity filter alone cuts 2012-23 drop $941 -> $548 but 1990-2011 stays $1,159-1,502.
Hindsight check (crash_all.py): only 4 of 426 configs keep 1990-2011 under $700 even when picked looking at 1990-2011
(about what luck gives: random-timed warnings with the same on/off pattern pass 2.5% of the time). The best hindsight one
(yield curve inverted in last 2 years OR Fed hiking >1pt) still fails US30/Russell/DAX and trades almost nothing in 2023-25.
Why it cannot work: the plan is already flat in the big crashes (2008 and most of 2000-02 have no trades because every bot
needs price above its 200-day average). The losses come from choppy up-trend years (1991, 1994, 1996, 1999, 2004, 2010-11,
2018, 2022 H1) that no recession or credit warning flags.

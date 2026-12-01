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

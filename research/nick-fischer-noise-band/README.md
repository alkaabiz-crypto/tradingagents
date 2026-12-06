# Nick Fischer (nickafischer) one-trade-a-day rule on US500 / USTEC CFDs

Dec 6 2026. Source: Instagram reels by nickafischer ("1DTE Python Bots", Oct 3 2026, 73K likes; "Daytrading bots", Oct 15).
His reels are showcases ("Scalp City" dashboard, QQQ/SPY/IWM towers, "$72,000 in just over a month").
He never states exit rules or size. The one-trade-a-day rule below is the Nov 20 reel as written up by a fan
repo (loganthorpe24-crypto/Options-). He trades 0DTE/1DTE options. We test the same signal on Exness CFDs.

## Rule tested
- 9:30-9:45 NY opening range; 20-day average |move from open| per minute ("noise band", x1.25); 5-day ATR; session VWAP (no volume in histdata, so a time-average typical price stands in).
- Check each 10-minute close 10:00-14:00 NY. Long if close > OR high + 0.3 ATR AND above upper band AND above VWAP. Short mirror. First signal only, 1 trade a day.
- Enter next minute open. Exit 15:45 NY (his +4 ATR trail never arms on an index).
- Size: US500 0.14 lot, USTEC 0.05 lot. Costs: US500 0.6 pt, USTEC 2.0 pt round trip (scaled with price). $ scaled to today's price.
- Feb-Jul 2023 skipped (histdata holes).

## Data audit: PASSED
- 9:30 open spike at the right UTC minute in winter, summer and all US/EU DST-mismatch weeks 2015-2026 (SPX + NDX).
- 16:00 close vs Yahoo ^GSPC/^NDX: daily return corr 0.9985 / 0.9992 at shift 0 (winter and summer both 0.999); +-60 min shifts much worse.
- Gold 17:00 NY break: 0 bars in the 17:00 hour, winter, summer and March mismatch weeks 2015/2023/2025.
- Not possible: 2000-2011 crash check (no free 1-min index data before 2012).

## Results (2012-2023 / 2024-Nov 2026, per year)
| Version | US500 | USTEC |
|---|---|---|
| Original, hold to 15:45 | -$18 / +$28, drop $446: FAIL | +$33 / +$128, drop $337, 54% win |
| + stop 0.5 ATR | -$2 / +$19: FAIL | +$57 / +$74, drop $250, 52% win |
| + stop 0.25 ATR | +$6 / +$38: FAIL (weak) | +$50 / +$84, drop $295, 43% win |
| Small targets 0.05-0.3 ATR (68-90% win) | all lose 2012-23 | all lose or ~0 2012-23 |

USTEC stop 0.5 ATR checks: beats random direction (98th pct both periods); beats naive "trade with the open move at a random time" 93rd pct 2012-23 but only 70th pct 2024+;
costs x2 still +$46/+$63; all 9 nearby settings positive in both periods. Profit is lumpy: 2018 +$264 and 2022 +$404, losing years 2019-2021. Longs carry it pre-2024.

## Verdict
- Small quick-win versions: FAIL on both.
- US500: FAIL.
- USTEC hold-to-close with 0.5 ATR stop: weak pass -> SHADOW candidate only. Big-move style (~50% win), profits come from wild years, no crash check possible. Not for real money.
- Same family as the 'QQQ OG/TREND' entries tested Nov 27 (failed).

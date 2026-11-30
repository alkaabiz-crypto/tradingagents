# histdata DST mismatch-week fix (Nov 30 2026, tradingagents)

## What was wrong
- From 2019, histdata 1-minute files follow the EU (London) daylight-saving calendar.
- So in the weeks when the US and EU clocks disagree, our loader put every bar 1 hour early. Those weeks are mid-March (about 3 weeks) and late Oct to early Nov (1 week), about 15-20 trading days a year.
- 2012-2018 files follow New York DST and were already right.
- The Nov 29 fix (tz_localize America/New_York) checked only January and July, so it missed this.

## Checks (dst_check/)
- **anchor3.py, SPXUSD:** in the mismatch windows of 2019-2026, the old loader shows the 9:30 NY open spike at 8:30 (8 of 8 years BAD). The fixed loader puts it at 9:30. 2023 is the exception: the 8:30 CPI spike and the open are tied there, so the 16:00 close break was checked instead, and it is right.
- **xcheck.py, second source (Yahoo ES=F 5-min):**
  - Mismatch week Oct 26-30 2026: old loader best match at a +60 min lag (corr 0.98), fixed loader at 0 min (0.98).
  - Normal weeks: both at 0 min.
- **Fix:** code/hdload.py `stamps_to_utc`. Before 2019 it uses New York DST. From 2019 it uses EST plus London DST. prep.py and audit_recheck/load.py now use it.

## Re-test of every paper bot (dst_check/ev.py, same engine and costs, 2012-03 to 2026-11-13, today's prices)
Each cell is $ (or $ / worst drop). The old loader reproduces the published numbers (A 2024+ $1,055 drop $85, U $601, W $624 ...).

| Bot | 2019-23 $ old -> fixed | 2024+ $ old -> fixed | worst drop old -> fixed | verdict |
|---|---|---|---|---|
| A US500 %R2 calm | 1069 -> 826 | 1055 -> 1112 | -267 -> **-338** (Nov 2023); 2023 now a losing year | **FAILS the $300 bar** |
| B %R2 calm 5-day | 426 -> 346 | 504 -> 525 | -169 -> -287 | passes, thin |
| U USTEC %R5 | 658 -> 691 | 601 -> 598 | -176 -> -176 | unchanged |
| I IBS long | 812 -> 794 | 649 -> 617 | -258 -> -258; 2023 now slightly negative | passes |
| T IBS<0.1 | 656 -> 769 | 865 -> 836 | -250 -> -250; 2020 no longer negative | better |
| W Turnaround Tue | 439 -> 432 | 624 -> 608 | -210 -> -204 | unchanged |
| D 2-signal dip | 547 -> 422 | 578 -> 609 | -169 -> -220; 2023 now negative | passes |
| L 5-day low | 482 -> 511 | 343 -> 368 | -181 -> -263 | passes |
| Q 3-signal quick | 263 -> 240 | 196 -> 215 | -104 -> -103 | unchanged |
| E dip VIX calm | 395 -> 372 | 295 -> 319 | -167 -> -167 | unchanged |
| V USTEC VIX reversal | 205 -> 241 | 208 -> 212 | -101 -> -101 | unchanged |
| G gold IBS (shadow) | 519 -> 570 | 468 -> 553 | -208 -> -208 | unchanged |
| G1 gold same-day | 579 -> 583 | 909 -> 754 | -251 -> **-359** (Mar 2026) | **FAILS** |
| G2 gold same-day 4 orders | 579 -> 583 | 1038 -> 1419 | -268 -> **-406** (Mar 2026) | **FAILS** |
| G3 gold quick | 381 -> 413 | 430 -> 499 | -208 -> -208 | unchanged |
| F1-F12 forex | small changes | small changes | all unchanged except F11 -104 -> -73; F9 2019 now slightly negative | all still pass |

10,000 AED plan (A+U+I+T+W on one account): worst drop $596 before and after (May 2021), under the -$700 kill. 2024+ drop $316 both.

Live paper bots are not affected: dca_paper.py replays Yahoo 1-min bars with true UTC times.

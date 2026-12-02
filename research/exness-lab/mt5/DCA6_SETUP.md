# DCA6 Expert Advisor (MT5): the 10,000 AED DCA mix (6 bots, Nov 30 2026)

Replaces DCA5_EA.mq5. Bot A was removed: it failed the $300 worst-drop limit after the histdata clock fix (see ../research/dca-signal-bots/DST_MISMATCH.md). Bots D and V were added. Mix backtest on corrected data: worst drop $518, no losing year 2012-26, 2024 +$1,129, 2025 +$1,370, 2026 +$993.

`DCA6_EA.mq5` runs six tradingagents DCA bots in one EA. Each bot has its own magic number:

| Code | Bot | Symbol | Lots (first order + adds) | Magic |
|---|---|---|---|---|
| U | USTEC %R5-90 calm | USTEC | 0.05 + 0.10 | 52002 |
| I | US500 IBS long | US500 | 0.14 + 0.14 + 0.14 | 52003 |
| T | US500 IBS<0.1 all-day | US500 | 0.14 + 0.28 | 52004 |
| W | US500 Turnaround Tuesday | US500 | 0.14 + 0.28 | 52005 |
| D | US500 2-signal dip (calm days) | US500 | 0.14 + 0.28 | 52006 |
| V | USTEC VIX reversal quick (TP 0.15 ATR) | USTEC | 0.05 + 0.05 + 0.05 | 52007 |

Rules are the same as the backtest and the paper bots (see ../dca_paper/INDEX.md).
- The EA decides once a day at 15:56 New York time, using the 09:30-15:55 New York bars.
- It converts server time to New York time itself, including daylight saving (server GMT+0).
- At 15:56 New York, Hazza's UAE clock shows 00:56 in winter and 23:56 in summer.
- Each bot stops by itself at -$300. All six close and stop together at -$700.
- Bot V needs yesterday's VIX close. The EA downloads it from Yahoo by itself (WebRequest). See step 7.
- Both kills count closed and open profit since `InpStartDate`.
- Log file: `MQL5/Files/DCA6_log.csv`.

## Logic check
- U, I, T and W are unchanged from DCA5. Their basket logic was checked basket by basket against the research backtest, Jan 2024 to Nov 2026 (U 103/103, I 91/91, T 115/115, W 81/81 the same).
- The new D and V signals were checked with `dca6_signal_check.py`. It runs the EA's Dip2Count and VixReversal logic in Python over 2012-2026, on the corrected 1-minute data. It agrees with the backtest/paper rules on every day: D on 3,615 of 3,615 days (574 signals), V on 3,624 of 3,624 days (121 signals).
- D and V use the same basket code (once-a-day entry, signal-off exit, trend-only adds) as I, T and U.

The .mq5 has NOT been compiled here, because MetaEditor runs only on Windows. Compile it (step 3) and run it on demo first.

## Known small differences from the backtest
- On US half-days (day after Thanksgiving, Christmas Eve), the backtest decides at the early close. The EA decides at 15:56.
- The backtest prices are the cash index. Exness US500/USTEC prices can sit a few points away from it, but the signals use ratios and barely move.

## Install on your PC (MT5 is already at D:\data claude btc\MT5)
1. Start MT5 with the desktop shortcut "MT5 Plan A (D drive)". It runs in portable mode.
2. If DCA5 is running, remove it from its chart first. Then copy `DCA6_EA.mq5` to `D:\data claude btc\MT5\MQL5\Experts\`.
3. Press F4 (MetaEditor), open DCA6_EA.mq5, and press F7. It must say 0 errors. If it shows an error, send me a screenshot of it.
4. Log in to the demo account first: File > Login to Trade Account.
   - Use a demo with the same type as your real account: Standard, swap-free, 1:200.
   - Set the balance to $2,720 (10,000 AED).
   - The account must be "hedging", which Exness MT5 accounts are by default.
5. In Market Watch (Ctrl+M), show US500 and USTEC. A name with an "m" suffix is found automatically.
6. Load 14 months of 1-minute history:
   - Tools > Options > Charts, set "Max bars in chart" to Unlimited, then restart MT5.
   - Open a US500 M1 chart and hold the Home key until it stops loading (about 14 months back).
   - Do the same on a USTEC M1 chart.
7. Allow algo trading: Tools > Options > Expert Advisors, tick "Allow algorithmic trading". The Algo Trading button on the toolbar must be green.
   - In the same window, tick "Allow WebRequest for listed URL" and add `https://query1.finance.yahoo.com`. Bot V needs this to read yesterday's VIX.
   - If it is missing, V just skips its trades and logs "VIX download failed".
8. Drag DCA6_EA from the Navigator onto the US500 M1 chart.
   - In Inputs, set InpStartDate to today.
   - Leave the lots, kills and magic numbers as they are.
   - On the Common tab, tick "Allow Algo Trading".
9. Check the Experts tab. It should say "DCA6 ready: US500 / USTEC, server GMT+0, New York now ...". The New York time must be correct.
10. Leave MT5 running. The PC has to be on at 15:56 New York and while baskets are open, or use a VPS (see SETUP.md).
11. Run on demo for 2-4 weeks. Every day, compare DCA6_log.csv with the paper board (Indices: U, I, T, W, D, V).

The EA must not run on two charts or two terminals at once, or it will double the orders.

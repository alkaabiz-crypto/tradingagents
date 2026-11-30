# DCA5 Expert Advisor (MT5): the 10,000 AED DCA mix

`DCA5_EA.mq5` runs five tradingagents DCA bots in one EA. Each bot has its own magic number:

| Code | Bot | Symbol | Lots (first order + adds) | Magic |
|---|---|---|---|---|
| A | US500 %R2-80 calm | US500 | 0.14 + 0.21 + 0.32 | 52001 |
| U | USTEC %R5-90 calm | USTEC | 0.05 + 0.10 | 52002 |
| I | US500 IBS long | US500 | 0.14 + 0.14 + 0.14 | 52003 |
| T | US500 IBS<0.1 all-day | US500 | 0.14 + 0.28 | 52004 |
| W | US500 Turnaround Tuesday | US500 | 0.14 + 0.28 | 52005 |

Rules are the same as the backtest and the paper bots (see ../dca_paper/INDEX.md).
- The EA decides once a day at 15:56 New York time, using the 09:30-15:55 New York bars.
- It converts server time to New York time itself, including daylight saving (server GMT+0).
- At 15:56 New York, Hazza's UAE clock shows 00:56 in winter and 23:56 in summer.
- Each bot stops by itself at -$300. All five close and stop together at -$700.
- Both kills count closed and open profit since `InpStartDate`.
- Log file: `MQL5/Files/DCA5_log.csv`.

## Logic check
`dca5_mirror_check.py` replays the EA's rules in Python over Jan 2024 to Nov 2026 on the same 1-minute data. It compares every basket with the research backtest:

| Bot | Baskets | Same open, close and P&L |
|---|---|---|
| A | 68 | 68 |
| U | 103 | 103 |
| I | 91 | 91 |
| T | 115 | 115 |
| W | 81 | 81 |

The .mq5 has NOT been compiled here, because MetaEditor runs only on Windows. Compile it (step 3) and run it on demo first.

## Known small differences from the backtest
- On US half-days (day after Thanksgiving, Christmas Eve), the backtest decides at the early close. The EA decides at 15:56.
- The backtest prices are the cash index. Exness US500/USTEC prices can sit a few points away from it, but the signals use ratios and barely move.

## Install on your PC (MT5 is already at D:\data claude btc\MT5)
1. Start MT5 with the desktop shortcut "MT5 Plan A (D drive)". It runs in portable mode.
2. Copy `DCA5_EA.mq5` to `D:\data claude btc\MT5\MQL5\Experts\`.
3. Press F4 (MetaEditor), open DCA5_EA.mq5, and press F7. It must say 0 errors. If it shows an error, send me a screenshot of it.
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
8. Drag DCA5_EA from the Navigator onto the US500 M1 chart.
   - In Inputs, set InpStartDate to today.
   - Leave the lots, kills and magic numbers as they are.
   - On the Common tab, tick "Allow Algo Trading".
9. Check the Experts tab. It should say "DCA5 ready: US500 / USTEC, server GMT+0, New York now ...". The New York time must be correct.
10. Leave MT5 running. The PC has to be on at 15:56 New York and while baskets are open, or use a VPS (see SETUP.md).
11. Run on demo for 2-4 weeks. Every day, compare DCA5_log.csv with the paper board (Indices: A, U, I, T, W).

The EA must not run on two charts or two terminals at once, or it will double the orders.

# TA_MixA_EA (tradingagents MIX A, 7 bots, one EA) - Dec 4 2026
SHADOW / DEMO ONLY. Rules = robust_dip_paper.py bot() + mixA_paper.py (research/portfolio_dec4/README.md).
Slots (magic 83000+slot; 82000 is TA_WVF_EA): 0 US500 %R10 dip, 1 US500 3-down quick (TP 0.3), 2 USTEC 3-down, 3 UK100 3-down, 4 JP225 3-down, 5 FR40 3-down (TP 0.8, stop 3 ATR), 6 US500 Turn of Month (exit RSI2>65, no stop).
Size: broker minimum lot on every slot (US500 0.14, USTEC 0.05, UK100 0.05, JP225 3.0, FR40 0.05). Kill: P&L since start <= -$400 (closed + open) -> close all, stop.
Daily bars = local cash sessions from M30 (same clock as TA_Down3Q_EA). Decisions in the 15 min after each cash close: close-rule exits first, then entries. TP/stop at broker 24h.
Overlaps TA_Down3Q_EA (81xxx) on US500/USTEC/UK100/JP225/FR40 signals: on the same demo both will open orders (separate magics, more margin).

## Mirror check (mixa_mirror.py, result in mixa_mirror_result.txt, trades in mixa_mirror_trades.csv)
Same histdata 1-min CFD data for both (Athens-7h -> UTC). Paper bot() on cash-session bars vs a Python port of the EA, 2024-01-02 to 2026-11-13:
paper 215 trades $1,253 ($438/yr), EA port 220 trades $1,218 ($425/yr); 210 entry days identical.
Differences: TOM 2024-01-31 and 2024-03-25 = warm-up only (histdata Feb-Jul 2023 holes left <200 sessions; live EA loads 340 days of M30);
5 one-day shifts from M30 vs minute session closes (as in the TA_Down3Q mirror); exit days differ on ~25% because broker TP/stop work 24h vs paper daily cash H/L (by design).
Data audit PASSED: EA clock vs tz database 0 differences 2024-30; cash-open spike at the right local minute for all 5 indices in winter, summer and US/EU mismatch weeks 2024-26;
CFD cash-close up/down days agree with official Yahoo closes 94-99%. (2023 mismatch weeks are unclear for SPX because of histdata holes; 2023 is warm-up only.)
Not compiled here (no MetaEditor in the cloud): compile + MT5 tester run on the PC.

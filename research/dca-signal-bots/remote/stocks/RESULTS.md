# US stock CFDs (Exness Standard) - status: BLOCKED, no data

No results yet. Nothing was backtested.

- Alpaca market data (data.alpaca.markets) answers HTTP 401 for every request: sip and iex feeds, with and without dummy
  APCA headers. The proxy does not add Alpaca credentials in this environment.
- Dukascopy stock CFD minute data, the fallback that was tried, is blocked by the egress proxy (connection reset).
- So no symbol has been audited, and none passed.

The pipeline is ready. It was smoke-tested on synthetic data that was deleted afterwards.
1. `python alpaca_dl.py AAPL MSFT NVDA AMZN GOOGL META TSLA NFLX AMD JPM SPY QQQ` writes 1-min bars to alp/{SYM}.csv.gz (UTC, adjustment=all, sip then iex).
2. `python -c "import prep; [prep.build(s) for s in prep.STK]"` keeps 09:30-15:59 NY and makes the decision at 15:55 NY.
3. `python stock_audit.py AAPL ... SPY` checks the open spike in Jan and Jul, the Jan/Jul profile lag, Yahoo closes (winter and summer, +-1 day shift) and SPY vs SPXUSD.
4. Run `python portall.py P`, then `python quickopt.py P 2500 ibs,ibs10,low5,low10,rsi2,rsi3,down3,connorsR3,wr2,wr10,candle_rev_trend,ibs_rsi2,turn_tue,fri_dip`,
   then `python quickval.py P 12 <same>` and `python quickwf.py P 0 <same>`. All of these use Pool(3).

Changes from the engine:
- pre = 2016-2023 and post = 2024+.
- Weekly and 1-year random windows start in 2016.
- The walk-forward picks on 2016-2020 and tests on 2021-26.
- portall y0 = 2016.

Cost assumptions are not verified, because the Exness spec page returned 403:
- 1 share per lot, min lot 1, whole-share lot step.
- Spread is 0.05% of the price and slippage is 0.02%, both taken at today's price.
- Swap-free status is assumed.
- A third-party snapshot showed an AAPL spread of 0.09 points, which fits 0.05%.

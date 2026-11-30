#!/bin/bash
# usage: fxo_run.sh P1 P2 ... ; full pipeline per audited market (3 worker processes max)
cd /home/user/dca_x
S=ibs,ibs10,low5,low10,rsi2,rsi3,down3,connorsR3,wr2,wr10,candle_rev_trend,ibs_rsi2,turn_tue,fri_dip
for P in "$@"; do
  [ -s res/fxo/portall_$P.log ] || python portall.py $P > res/fxo/portall_$P.log 2>&1
  [ -s res/fxo/qo_$P.log ] || python quickopt.py $P 2500 $S > res/fxo/qo_$P.log 2>&1
  python quickval.py $P 12 $S > res/fxo/qv_$P.log 2>&1
  python quickwf.py $P 0 $S > res/fxo/wf_$P.log 2>&1
  echo $P finished $(date)
done

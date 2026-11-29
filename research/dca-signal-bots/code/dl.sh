cd /home/user/dca
for p in SPXUSD NSXUSD XAUUSD EURUSD BCOUSD; do
 for y in $(seq 2012 2025); do bash hd.sh $p $y; done
 for m in $(seq 1 11); do bash hd.sh $p 2026 $m; done
done
for y in $(seq 2019 2026); do for m in $(seq -w 1 12); do f=bn/BTCUSDT-1m-$y-$m.zip; [ -s $f ] || curl -sf -o $f https://data.binance.vision/data/spot/monthly/klines/BTCUSDT/1m/BTCUSDT-1m-$y-$m.zip; done; done
echo DONE

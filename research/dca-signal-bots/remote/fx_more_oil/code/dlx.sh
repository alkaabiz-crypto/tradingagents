cd /home/user/dca_x
for y in 2024 2025; do bash hd.sh WTIUSD $y; for m in $(seq 1 12); do bash hd.sh WTIUSD $y $m; done; done
for m in 1 2 3 4 5; do bash hd.sh WTIUSD 2026 $m; done
find fx -size 0 -delete; echo WTIDONE
for p in USDCAD USDCHF NZDUSD EURJPY GBPJPY EURGBP AUDJPY EURCHF EURAUD GBPAUD; do for y in $(seq 2012 2025); do bash hd.sh $p $y; done; for m in $(seq 1 11); do bash hd.sh $p 2026 $m; done; echo $p done; done
find fx -size 0 -delete; echo DONE

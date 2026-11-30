cd /home/user/dca
for p in ETXEUR FRXEUR AUXAUD HKXHKD; do for y in $(seq 2012 2025); do bash hd.sh $p $y; done; for m in $(seq 1 11); do bash hd.sh $p 2026 $m; done; done
find fx -size 0 -delete; echo DONE

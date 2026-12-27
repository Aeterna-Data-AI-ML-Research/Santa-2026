#!/bin/bash
# fillgap.sh END_EPOCH ids.. : whenever fewer than 6 slow runs are active, start one on the next puzzle with a published shorter length, sized to end by END
cd /Volumes/pics/kaggle/santa/elfsearch/cpp; END=$1; shift; s=${SEED0:-9500}
sleep 60
for k in "$@"; do
  while [ "$(pgrep -f 'elfsearch/cpp/vslow[0-9]* ' | wc -l)" -ge 6 ]; do sleep 20; [ $((END-$(date +%s))) -lt 2300 ] && break 2; done
  left=$((END-$(date +%s))); [ $left -lt 2300 ] && break
  T=$((left*100/126)); [ $T -gt 5500 ] && T=5500; s=$((s+10)); echo "$(date +%H:%M) start $k for $T CPU s"
  nice -n 15 python3 slowmac.py 1 $T $END $k SEED=$s A40=17 A60=8 >> slowmac.log 2>&1 &
  sleep 25
done
wait; echo done; grep -E "seed 9[0-9]{3}" slowmac.log; grep -A6 "end -.*seed 9" slowmac.log

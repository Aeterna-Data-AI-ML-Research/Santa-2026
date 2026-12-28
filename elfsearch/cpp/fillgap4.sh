#!/bin/bash
# fillgap3.sh END_EPOCH ids.. (TMAX = CPU s per run, MINL = least seconds left to start one) : whenever fewer than MAXW (default 1) slow runs are active, start one on the next puzzle with a published shorter length, sized to end by END
cd /Volumes/pics/kaggle/santa/elfsearch/cpp; END=$1; shift; s=${SEED0:-9500}
sleep 60
for a in "$@"; do k=${a%%:*}; M=${a#*:}; [ "$M" = "$a" ] && M=${TMAX:-5500}     # an id may carry its own run length: 0229:5500
  while [ "$(pgrep -f 'elfsearch/cpp/vslow[0-9]* ' | wc -l)" -ge ${MAXW:-1} ]; do sleep 20; [ $((END-$(date +%s))) -lt ${MINL:-2300} ] && break 2; done
  left=$((END-$(date +%s))); [ $left -lt ${MINL:-2300} ] && break
  T=$((left*100/126)); [ $T -gt $M ] && T=$M; s=$((s+10)); echo "$(date +%H:%M) start $k for $T CPU s"
  nice -n 15 python3 slowmac.py 1 $T $END $k SEED=$s A40=17 A60=8 >> slowmac.log 2>&1 &
  sleep 25
done
wait; echo done

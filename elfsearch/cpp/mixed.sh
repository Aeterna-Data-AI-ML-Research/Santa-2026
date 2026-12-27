#!/bin/bash
# mixed.sh PARENT : give every slot that the old queue frees to a mixed-size puzzle. New runs of the old queue (seed 7010 and up) are ended at once so that it drains; its older runs finish normally
cd /Volumes/pics/kaggle/santa/elfsearch/cpp
END=$(date -j -f '%Y-%m-%d %H:%M' '2026-12-27 05:55' +%s); LAST=$(date -j -f '%Y-%m-%d %H:%M' '2026-12-27 04:35' +%s)
IDS="0920 0105 0734 0673 0441 0408 0482"; SEED=8000
while [ $(date +%s) -lt $LAST ] && [ -n "$IDS" ]; do
  for p in $(pgrep -P $1 vslow); do
    s=$(ps -o command= -p $p | awk '{print $3}'); [ -n "$s" ] && [ "$s" -ge 7010 ] && kill $p
  done
  n=$(pgrep -f 'cpp/vslow[0-9] 3600' | wc -l)
  if [ $n -lt 6 ]; then
    sleep 4; m=$(pgrep -fl 'cpp/vslow[0-9] 3600' | awk '$4<7010 || $4>=8000' | wc -l)
    if [ $m -lt 6 ]; then
      set -- $1 $IDS; id=$2; IDS=$(echo $IDS | cut -s -d' ' -f2-); SEED=$((SEED+10))
      nohup python3 slowmac.py 1 3600 $END $id HI=5 LO=.25 SEED=$SEED A40=20 A60=10 >> slowmac.log 2>&1 &
      echo "$(date +%H:%M) started $id"; sleep 5
    fi
  fi
  sleep 5
done
echo "$(date +%H:%M) done"

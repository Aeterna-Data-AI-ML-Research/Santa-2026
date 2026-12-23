#!/bin/bash
# round2.sh : when a search notebook has finished and its log was collected, start its second round with fresh starts (private notebooks only)
S=/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad; K=$(ls -d ~/Library/Python/*/bin | head -1)/kaggle; cd /Volumes/pics/kaggle/santa/elfsearch/cpp
left="1 2 3 4"
while [ -n "$left" ]; do
  [ "$(date +%H%M)" -gt 1000 ] && { echo "stopped, not started: $left"; exit 1; }
  next=""
  for i in $left; do
    n=santa-2026-engine-search-$i; [ $i = 4 ] && n=santa-2026-own-value-set-annealer
    st=$($K kernels status moranzavdi/$n 2>&1)
    if echo "$st" | grep -qi "complete\|error"; then
      echo "$(date +%H:%M) $n finished: $(echo "$st" | grep -oi 'complete\|error' | head -1)"; t=$(date +%s)
      for w in $(seq 1 30); do [ "$(stat -f %m $S/live/logs/s$i.txt)" -gt $t ] && break; sleep 20; done
      cp $S/live/logs/s$i.txt $S/live/logs_r1_s$i.txt
      python3 starts.py | cut -c1-60; python3 starts.py all | cut -c1-60
      H=$(python3 -c "import time;l=time.localtime();print(round(max(.5,(12+2/60)-(l.tm_hour+l.tm_min/60)-.05),2))")
      PARTS=4 ENG=vsr BODY=search_body_v6 OUT=k2search python3 kaggle/build_k.py $H | sed -n ${i}p
      if [ "$(grep -ciE 'moran[^z]|gmail|/Users/|/Volumes/' kaggle/k2search$i/run.py)" != 0 ]; then echo "private words found, not started"; exit 1; fi
      $K kernels push -p kaggle/k2search$i 2>&1 | grep -v Warning | tail -1 | cut -c1-120
    else next="$next $i"; fi
  done
  left=$(echo $next); [ -n "$left" ] && sleep 60
done
echo "$(date +%H:%M) all four notebooks are in round 2"

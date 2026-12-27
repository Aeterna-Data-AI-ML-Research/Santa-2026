#!/bin/bash
# next12.sh : when the four search notebooks end round eleven, save logs, merge gains (refereed by merge_wins.py), build and push round twelve to end at 11:24
cd /Volumes/pics/kaggle/santa/elfsearch/cpp; S=/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad; K=$(ls -d ~/Library/Python/*/bin | head -1)/kaggle; mkdir -p $S/r11logs
slug() { [ $1 = 4 ] && echo moranzavdi/santa-2026-own-value-set-annealer || echo moranzavdi/santa-2026-engine-search-$1; }
for q in 1 2 3 4; do R=$(slug $q)
  while true; do s=$($K kernels status $R 2>/dev/null | tail -1); case "$s" in *RUNNING*|*QUEUED*|"") ;; *) break;; esac; [ $(date +%H%M) -gt 1004 ] && echo "$q still running at 10:04" && exit 1; sleep 30; done
  perl -e 'alarm 40; exec @ARGV' $K kernels logs $R 2>/dev/null > $S/r11logs/s$q.txt; echo "$(date +%H:%M) $q ended: $(python3 logprog.py PROGRAM $S/r11logs/s$q.txt | wc -l | tr -d ' ') programs"
done
python3 logprog.py PROGRAM $S/r11logs/s?.txt > $S/r11logs/wins_all.jsonl
while pgrep -f 'livelog.sh|merge_wins.py' >/dev/null; do sleep 3; done
[ -s $S/r11logs/wins_all.jsonl ] && python3 merge_wins.py $S/r11logs/wins_all.jsonl | tail -3
H=$(python3 -c "import time;print(round((time.mktime((2026,12,27,11,24,0,0,0,-1))-time.time()-150)/3600,2))")
PLAN=$S/plan_r12.json ENG=vslow OUT=slow12_ python3 kaggle/build_slow.py $H | tail -4
for q in 1 2 3 4; do d=kaggle/slow12_$q
  n=$(grep -v '^POOL=' $d/run.py | grep -ciE 'moran[^z]|gmail|/Users/|/Volumes/'); p=$(grep -c '"is_private": true' $d/kernel-metadata.json)
  [ "$n" != 0 -o "$p" != 1 ] && echo "$q NOT pushed: privacy $n private $p" && continue
  echo "$(date +%H:%M) search $q: $(grep -E '^HOURS=[0-9]' $d/run.py) $(grep -o '"id": "[^"]*"' $d/kernel-metadata.json) $($K kernels push -p $d 2>&1 | grep -v outdated | tail -1 | cut -c1-60)"
done

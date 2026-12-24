#!/bin/bash
# r4end.sh : wait until the four round-four searches have finished (or 00:30), merge their last gains and save their logs as round 4
S=/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad; K=$(ls -d ~/Library/Python/*/bin | head -1)/kaggle; cd /Volumes/pics/kaggle/santa/elfsearch/cpp
names="santa-2026-engine-search-1 santa-2026-engine-search-2 santa-2026-engine-search-3 santa-2026-own-value-set-annealer"
while :; do
  n=0; for r in $names; do perl -e 'alarm 30; exec @ARGV' $K kernels status moranzavdi/$r 2>&1 | grep -qiE "complete|error|cancel" && n=$((n+1)); done
  [ $n = 4 ] && break; h=$(date +%H%M); [ "$h" -ge 0030 ] && [ "$h" -lt 1200 ] && { echo "$(date +%H:%M) only $n of 4 finished, stopping the wait"; break; }
  sleep 120
done
sleep 60; ./livelog.sh 2>/dev/null | cut -c1-80; for q in 1 2 3 4; do cp $S/live/logs/s$q.txt $S/live/logs_r4_s$q.txt; done
python3 -I $S/tools/verify.py $S/live/best.csv | tail -1; echo "$(date +%H:%M) round 4 collected"

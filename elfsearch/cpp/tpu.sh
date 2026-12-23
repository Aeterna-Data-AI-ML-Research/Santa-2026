#!/bin/bash
# tpu.sh HOURS LAST_HHMM : when the TPU session is free, save its log, build the large search with fresh starts and push it (private notebook, one TPU session at a time)
S=/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad; K=$(ls -d ~/Library/Python/*/bin | head -1)/kaggle; cd /Volumes/pics/kaggle/santa/elfsearch/cpp; R=moranzavdi/santa-2026-engine-search-5
L=$(date -j -f "%Y-%m-%d %H:%M" "2026-12-23 $2" +%s); q=""
while [ "$(date +%s)" -lt $((L-1800)) ]; do
  st=$($K kernels status $R 2>&1 | grep -oE "QUEUED|RUNNING|COMPLETE|ERROR|CANCEL[A-Z_]*" | head -1); [ "$st" != "$q" ] && { echo "$(date +%H:%M) $st"; q=$st; }
  case "$st" in COMPLETE|ERROR|CANCEL*)
    perl -e 'alarm 40; exec @ARGV' $K kernels logs -f $R > $S/live/tpu_prev_$(date +%H%M).txt 2>/dev/null; cut -c1-300 $S/live/tpu_prev_*.txt | grep -v outdated | grep -v "PROGRAM\|END_SET\|UNFIT" | tail -14
    python3 starts.py | cut -c1-60; python3 starts.py all | cut -c1-60; PARTS=1 MAXS=8 ENG=vsr BODY=search_body_t OUT=tsearchA python3 kaggle/build_t.py $1 $L
    [ "$(grep -ciE 'moran[^z]|gmail|/Users/|/Volumes/' kaggle/tsearchA1/run.py)" != 0 ] && { echo "private words found, not started"; exit 1; }
    O=$($K kernels push -p kaggle/tsearchA1 2>&1 | grep -v outdated); echo "$(date +%H:%M) $O" | cut -c1-200; echo "$O" | grep -q "successfully pushed" && exit 0;; esac
  sleep 40
done; echo "too late to start"; exit 1

#!/bin/bash
# watch_s.sh ROUND : wait for the three search notebooks, download, merge refereed gains, retry sets that did not fit, print statistics
S=/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad; K=$(ls -d ~/Library/Python/*/bin | head -1)/kaggle; cd /Volumes/pics/kaggle/santa/elfsearch/cpp; sleep ${2:-60}; DS=""
for q in 1 2 3; do R=moranzavdi/santa-2026-engine-search-$q
  for i in $(seq 1 500); do T=$($K kernels status $R 2>&1); echo "$T" | grep -qE "COMPLETE|ERROR|CANCEL" && break; sleep 90; done
  D=$S/search_r$1_$q; mkdir -p $D; $K kernels output $R -p $D -o >/dev/null 2>&1; echo "$q $(echo "$T" | grep -o 'KernelWorkerStatus.[A-Z_]*') files: $(ls $D | tr '\n' ' ')"; DS="$DS $D"; [ -s $D/wins.jsonl ] && python3 merge_wins.py $D/wins.jsonl; done
python3 collect_s.py $DS; [ -s retry_wins.jsonl ] && python3 merge_wins.py retry_wins.jsonl; echo "best total now: $(cat $S/live/last_total) submitted"; date

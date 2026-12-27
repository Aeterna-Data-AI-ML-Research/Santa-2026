#!/bin/bash
# next11.sh q : when search notebook q ends its round, save its log, merge its gains (refereed by merge_wins.py), then push its round 11 part to end at 09:56
cd /Volumes/pics/kaggle/santa/elfsearch/cpp; S=/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad; K=$(ls -d ~/Library/Python/*/bin | head -1)/kaggle; q=$1; R=moranzavdi/santa-2026-engine-search-$q
while true; do s=$($K kernels status $R 2>/dev/null | tail -1); case "$s" in *RUNNING*|*QUEUED*|"") ;; *) break;; esac; [ $(date +%H%M) -gt 0815 ] && echo "$q still running at 08:15" && exit; sleep 40; done
perl -e 'alarm 40; exec @ARGV' $K kernels logs $R 2>/dev/null > $S/r10logs/s$q.txt; grep -E '^run|^WIN|UNFIT' $S/r10logs/s$q.txt | cut -c1-120
sed -n 's/.*PROGRAM \({.*}\).*/\1/p' $S/r10logs/s$q.txt > $S/r10logs/wins$q.jsonl
while pgrep -f 'livelog.sh|merge_wins.py' >/dev/null; do sleep 3; done
[ -s $S/r10logs/wins$q.jsonl ] && python3 merge_wins.py $S/r10logs/wins$q.jsonl | tail -2
H=$(python3 -c "import time;print(round((time.mktime((2026,12,27,9,56,0,0,0,-1))-time.time()-120)/3600,2))"); sed -i '' "s/^HOURS=[0-9.]*$/HOURS=$H/" kaggle/slow11_$q/run.py
echo "$(date +%H:%M) search $q: $(grep -E '^HOURS=[0-9]' kaggle/slow11_$q/run.py) $($K kernels push -p kaggle/slow11_$q 2>&1 | grep -v outdated | tail -1 | cut -c1-45)"

#!/bin/bash
# wait_push.sh N HH MM : at HH:MM today print the chain log and the status of search notebooks 1-4 (to check round N went out)
S=/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad; K=$(ls -d ~/Library/Python/*/bin | head -1)/kaggle
T=$(python3 -c "import time;t=time.localtime();print(int(time.mktime((t.tm_year,t.tm_mon,t.tm_mday,$2,$3,0,0,0,-1))-time.time()))"); [ $T -gt 0 ] && sleep $T
date +%H:%M; tail -14 $S/night/chain.log | cut -c1-210
for q in 1 2 3; do echo "search-$q: $(perl -e 'alarm 30; exec @ARGV' $K kernels status moranzavdi/santa-2026-engine-search-$q 2>&1 | grep -v outdated | tail -1 | sed 's/.*has status //')"; done
echo "annealer: $(perl -e 'alarm 30; exec @ARGV' $K kernels status moranzavdi/santa-2026-own-value-set-annealer 2>&1 | grep -v outdated | tail -1 | sed 's/.*has status //')"
for q in 1 2 3 4; do d=/Volumes/pics/kaggle/santa/elfsearch/cpp/kaggle/slow$1_$q; echo "notebook $q: $(grep -o 'RUNS=[0-9]*' $d/run.py | head -1) $(grep -E '^HOURS=[0-9]' $d/run.py) queue $(grep -o '^ORDER=.*' $d/run.py | tr ',' '\n' | wc -l | tr -d ' ')"; done
cat $S/lentest_r$1.json 2>/dev/null | cut -c1-200; tail -2 $S/night/autopilot.log | cut -c1-150

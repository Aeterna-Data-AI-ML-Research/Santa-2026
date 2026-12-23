#!/bin/bash
# guard.sh MINUTES : push pending searches when Kaggle has a free slot (main notebook goes first), merge gains from live logs, return on a gain or after MINUTES
S=/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad; K=$(ls -d ~/Library/Python/*/bin | head -1)/kaggle; cd /Volumes/pics/kaggle/santa/elfsearch/cpp; E=$(( $(date +%s) + 60*$1 )); n=0
total() { python3 - <<'P'
from run_vsa import *
print(sum(map(len,rd('/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/live/best.csv').values())))
P
}
T0=$(total)
while [ $(date +%s) -lt $E ]; do
  if ! pgrep -f auto_main.sh >/dev/null && [ -s pending.txt ]; then q=$(head -1 pending.txt); O=$($K kernels push -p kaggle/$q 2>&1)
    if echo "$O" | grep -q "successfully pushed"; then echo "$(date +%H:%M) pushed $q: $(echo "$O" | grep -o 'version [0-9]*')"; sed -i '' 1d pending.txt; elif ! echo "$O" | grep -q "session count"; then echo "push problem $q: $O" | tail -2; exit 1; fi; fi
  n=$((n+1)); if [ $((n%5)) -eq 0 ]; then ./livelog.sh > live_last.txt 2>/dev/null; T=$(total); [ "$T" -lt "$T0" ] && { echo "$(date +%H:%M) GAIN $T0 -> $T"; cat live_last.txt; grep WIN hunt.log | tail -3; exit 0; }; fi
  sleep 90
done
echo "$(date +%H:%M) no gain yet, total $T0"; cat live_last.txt; tail -1 hunt.log; cat pending.txt | tr '\n' ' '

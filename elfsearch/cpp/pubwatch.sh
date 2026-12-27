#!/bin/bash
# pubwatch.sh END_EPOCH : fallback public check. If no public merge pass ran in the last 30 minutes (autopilot4 runs one with each own gain),
# run one pass of pubhour.sh; a shorter refereed public program lowers live/best.csv and autopilot4 then publishes and submits it.
S=/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad; cd /Volumes/pics/kaggle/santa/elfsearch/cpp
while [ $(date +%s) -lt $1 ]; do
  age=$(( $(date +%s) - $(stat -f %m $S/merged_hour.csv 2>/dev/null || echo 0) ))
  if [ $age -gt 1800 ] && ! pgrep -f 'pubhour.sh|bash ./publish.sh|gain.sh|merge_wins.py' >/dev/null; then
    echo "$(date +%H:%M) fallback public pass: $(./pubhour.sh $(( $(date +%s) + 2 )) 1 2>&1 | grep -E 'merged public|no shorter' | tail -1 | cut -c1-160)"
  fi
  sleep 240
done

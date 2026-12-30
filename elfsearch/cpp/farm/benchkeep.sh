#!/bin/bash
# benchkeep.sh END_EPOCH : keeps the job server running in research mode (test bench: queue lines only, idle when the queue is empty) until END
S=/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad; cd /Volumes/pics/kaggle/santa/elfsearch/cpp/farm
while [ $(date +%s) -lt $1 ]; do
  pgrep -f 'farm_master.py 8766' >/dev/null || { echo "$(date +%H:%M) starting job server (research mode)" >> $S/farm/farm.log; RESEARCH=1 nohup python3 farm_master.py 8766 >> $S/farm/master.log 2>&1 & }
  sleep 120
done

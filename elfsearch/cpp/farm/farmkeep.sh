#!/bin/bash
# farmkeep.sh END_EPOCH : keeps the farm job server running until END (restarts it if it stops)
S=/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad; cd /Volumes/pics/kaggle/santa/elfsearch/cpp/farm
while [ $(date +%s) -lt $1 ]; do
  pgrep -f 'farm_master.py 8766' >/dev/null || { echo "$(date +%H:%M) starting job server" >> $S/farm/farm.log; END=$1 nohup python3 farm_master.py 8766 >> $S/farm/master.log 2>&1 & }
  sleep 120
done

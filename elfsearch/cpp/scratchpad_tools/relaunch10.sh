#!/bin/bash
# relaunch10.sh : at 10:00 on 31 Dec the night's helpers end; this restarts them until 10:00 on 1 Jan (autopilot: merge and submit gains, at most one per live/gap seconds,
# within the cap in sub_count_d26; public watch; bench keeper; watcher for public-fresh records; keep the Mac awake)
S=/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad; cd /Volumes/pics/kaggle/santa/elfsearch/cpp; END=1798790400
while [ $(date +%s) -lt 1798704030 ]; do sleep 15; done
while pgrep -f 'autopilot6.sh 1798704000' >/dev/null; do sleep 10; done
nohup ./autopilot6.sh $END >> $S/night/autopilot.log 2>&1 &
nohup ./pubwatch.sh $END >> $S/night/pubwatch.log 2>&1 &
( cd farm && nohup ./benchkeep.sh $END > /dev/null 2>&1 & )
while pgrep -f 'pfwatch.py 1798704000' >/dev/null; do sleep 10; done
nohup python3 $S/pfwatch.py $END >> $S/night/pfwatch.log 2>&1 &
nohup caffeinate -i -t 86600 > /dev/null 2>&1 &
echo "$(date +%H:%M) helpers restarted until 10:00 on 1 Jan" >> $S/night/chain.log

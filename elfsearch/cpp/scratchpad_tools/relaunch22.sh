#!/bin/bash
# relaunch22.sh : at 22:00 on 30 Dec the day's helpers end; this restarts them until 10:00 on 31 Dec (autopilot: merge and submit gains, at most one per live/gap seconds,
# within the cap in sub_count_d26; public watch; bench keeper; keep the Mac awake)
S=/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad; cd /Volumes/pics/kaggle/santa/elfsearch/cpp; END=1798704000
while [ $(date +%s) -lt 1798660830 ]; do sleep 15; done
while pgrep -f 'autopilot6.sh 1798660800' >/dev/null; do sleep 10; done
nohup ./autopilot6.sh $END >> $S/night/autopilot.log 2>&1 &
nohup ./pubwatch.sh $END >> $S/night/pubwatch.log 2>&1 &
( cd farm && nohup ./benchkeep.sh $END > /dev/null 2>&1 & )
nohup caffeinate -i -t 43400 > /dev/null 2>&1 &
echo "$(date +%H:%M) helpers restarted until 10:00 on 31 Dec" >> $S/night/chain.log

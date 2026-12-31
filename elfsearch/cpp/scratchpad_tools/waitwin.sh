#!/bin/bash
# waitwin.sh MINUTES : wait for the next record found on the bench (a 'fit ... WIN' line added to farm.log after this script started) or MINUTES,
# then print the new fit lines and the runs by batch since the start
S=/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad; T0=$(date +%s); H0=$(date +%H:%M); N0=$(wc -l < $S/farm/farm.log)
while true; do
  n=$(tail -n +$((N0+1)) $S/farm/farm.log | grep -a -c " fit .*WIN ")
  [ "$n" -gt 0 ] && break
  [ $(( $(date +%s) - T0 )) -gt $(( $1 * 60 )) ] && break
  sleep 30
done
date +%H:%M
tail -n +$((N0+1)) $S/farm/farm.log | grep -a " fit " | tail -5 | cut -c1-200
cd $S && python3 -I $S/today.py $H0 | cut -c1-130
cat $S/live/last_total $S/live/sub_count_d26 | tr '\n' ' '

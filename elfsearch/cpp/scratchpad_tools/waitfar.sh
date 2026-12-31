#!/bin/bash
# waitfar.sh MINUTES : wait until batches far (76 runs) and far2 (124 runs) have finished or MINUTES passed, then print both tables and the control
S=/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad; END=$(( $(date +%s) + $1*60 ))
while [ $(date +%s) -lt $END ]; do
  A=$(grep -c 'bench=far ' $S/farm/queue.txt); B=$(grep -c 'bench=far2 ' $S/farm/queue.txt)
  R=$(curl -s -m 8 "http://127.0.0.1:8766/status?t=$(cat $S/farm/token)" | grep -c 'bench=far')
  [ "$A" = 0 ] && [ "$B" = 0 ] && [ "$R" = 0 ] && break
  sleep 300
done
sleep 2400   # the last runs take up to 37 minutes
date '+%d %H:%M'; python3 -I $S/f1.py far | cut -c1-200 | head -2; python3 -I $S/f1.py far2 | cut -c1-200 | head -6; python3 -I $S/farctl.py | head -2
python3 -I $S/tools/verify.py $S/live/best.csv | tail -1; cat $S/live/last_total; tail -2 $S/night/autopilot.log | cut -c1-160

#!/bin/bash
# waitbench.sh NAME RUNS MAXMIN : wait until bench batch NAME has RUNS results in farm.log (or MAXMIN minutes pass), then print its table
S=/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad; E=$(( $(date +%s) + $3*60 ))
while [ $(date +%s) -lt $E ]; do n=$(grep " run " $S/farm/farm.log | grep -c "bench=$1 "); [ "$n" -ge "$2" ] && break; sleep 30; done
date +%H:%M; python3 -I $S/bench.py $1; curl -s -m 8 "http://127.0.0.1:8766/status?t=$(cat $S/farm/token)" | grep -E "queue|^(mac|win)-" | cut -c1-100

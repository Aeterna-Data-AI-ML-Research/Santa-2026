#!/bin/bash
# wait33.sh N MAXMIN : wait until Kaggle round N has been collected (rNlogs/wins_all.jsonl), then print its run-length test and the bench batch 'len'
S=/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad; E=$(( $(date +%s) + $2*60 ))
while [ ! -e $S/r$1logs/wins_all.jsonl ] && [ $(date +%s) -lt $E ]; do sleep 60; done; sleep 240
date +%H:%M; python3 -I $S/lenread.py $1; echo "bench:"; python3 -I $S/f1.py len 2>&1 | grep runs | cut -c1-200; tail -6 $S/night/chain.log | cut -c1-170; tail -2 $S/night/autopilot.log | cut -c1-150

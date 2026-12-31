#!/bin/bash
# wait28.sh : wait until Kaggle round 28's logs are saved (nextr.sh writes r28logs/wins_all.jsonl last), then print the paired lookahead read. Gives up after 2.5 hours.
S=/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad; T0=$(date +%s)
until [ -e $S/r28logs/wins_all.jsonl ]; do [ $(( $(date +%s) - T0 )) -gt 9000 ] && echo "gave up waiting" && exit 1; sleep 30; done
sleep 90; date +%H:%M; python3 -I $S/lares.py $S/r28logs x; tail -6 $S/night/chain.log | cut -c1-170; tail -3 $S/night/autopilot.log | cut -c1-150

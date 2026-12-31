#!/bin/bash
# wait30.sh : wait until Kaggle round 30's logs are saved (nextr.sh writes r30logs/wins_all.jsonl last), then print the paired scan read. Gives up after 2.5 hours.
S=/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad; T0=$(date +%s)
until [ -e $S/r30logs/wins_all.jsonl ]; do [ $(( $(date +%s) - T0 )) -gt 21000 ] && echo "gave up waiting" && exit 1; sleep 30; done
sleep 90; date +%H:%M; python3 -I $S/lares.py $S/r30logs x; tail -6 $S/night/chain.log | cut -c1-170; tail -3 $S/night/autopilot.log | cut -c1-150
echo "wins and follow-ups in round 30:"; grep -ho "\"data\":\"\(WIN\|follow\|runf\)[^\\]*" $S/r30logs/s?.txt | cut -c9-120 | head -30

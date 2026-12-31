#!/bin/bash
# wait_round.sh N [MAXMIN] : wait until the logs of Kaggle round N are saved (rNlogs/s1.txt, written when round N+1 is prepared), then print the round by notebook
S=/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad; N=$1; T0=$(date +%s); MAX=${2:-480}
while [ ! -s $S/r${N}logs/s1.txt ]; do [ $(( $(date +%s) - T0 )) -gt $(( MAX * 60 )) ] && echo "no logs of round $N after $MAX minutes" && break; sleep 60; done
sleep 300; date +%H:%M; python3 -I $S/roundread.py $N | cut -c1-260; grep -a "search [1-4]: HOURS" $S/night/chain.log | tail -4 | cut -c1-120; cat $S/live/last_total $S/live/sub_count_d26

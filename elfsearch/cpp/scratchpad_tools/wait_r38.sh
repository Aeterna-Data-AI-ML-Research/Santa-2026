#!/bin/bash
# wait_r38.sh N : wait until Kaggle round N is pushed (its notebook 4 exists and chain.log has a fresh push line), then print the round's log lines
# and check that notebook 4 carries the descent plan
S=/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad; D=/Volumes/pics/kaggle/santa/elfsearch/cpp; N=${1:-38}; T0=$(date +%s)
n0=$(grep -a -c "search 4: HOURS" $S/night/chain.log)
while true; do
  n=$(grep -a -c "search 4: HOURS" $S/night/chain.log)
  [ -f $D/kaggle/slow${N}_4/run.py ] && [ "$n" -gt "$n0" ] && break
  [ $(( $(date +%s) - T0 )) -gt 12000 ] && echo "no push after 200 minutes" && break
  sleep 30
done
date +%H:%M
grep -a "round $N\|search [1-4]: HOURS\|descent\|normal plan" $S/night/chain.log | tail -9 | cut -c1-230
python3 -I $S/chk_round.py $N

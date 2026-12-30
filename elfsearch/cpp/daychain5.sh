#!/bin/bash
# daychain5.sh : Kaggle rounds 33-36 for 30-31 Dec, replacing daychain4.sh (30 Dec 12:45). Four notebooks per round (the account runs five batch sessions; one stays free for submissions).
# Each round's plan is written by scratchpad mkround.py when the round starts; its mode is read from scratchpad file roundmode (len = paired run-length test, rr = round-robin, long = all double length).
# Round 33 waits for round 32 (notebook 1) and round 32b (notebooks 5 6 7), which end at 15:00. Hours are counted from 27 Dec 00:00 (92 = 30 Dec 20:00).
cd /Volumes/pics/kaggle/santa/elfsearch/cpp; S=/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad
NBS="1 5 6 7" PUSH="1 2 3 4" WAIT=24000 PRE="python3 $S/mkround.py 33" ./nextr_c.sh 33 92 0 2>&1 | cut -c1-200 | tail -12
for r in "34 97" "35 102" "36 107"; do set -- $r
  WAIT=19000 PRE="python3 $S/mkround.py $1" ./nextr_c.sh $1 $2 0 2>&1 | cut -c1-200 | tail -12
done; echo "$(date +%H:%M) day chain 5 done"

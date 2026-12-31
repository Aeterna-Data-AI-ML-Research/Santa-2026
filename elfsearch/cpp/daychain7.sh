#!/bin/bash
# daychain7.sh : Kaggle rounds 42-46 for 1-2 Jan, after daychain6.sh (round 41 ends at 12:00 on 1 Jan). Four notebooks per round (the account runs five batch
# sessions; one stays free for submissions). Each round's plan is written by scratchpad mkround.py when the round starts (mode from scratchpad file roundmode;
# with scratchpad file rounddz one notebook runs the descent of other lineages' longer programs, mkround_dz.py). Hours are counted from 27 Dec 00:00
# (137 = 1 Jan 17:00, 157 = 2 Jan 13:00).
cd /Volumes/pics/kaggle/santa/elfsearch/cpp; S=/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad
while pgrep -f 'daychain6.sh' >/dev/null; do sleep 30; done
for r in "42 137" "43 142" "44 147" "45 152" "46 157"; do set -- $r
  WAIT=19000 PRE="python3 $S/mkround.py $1" ./nextr_c.sh $1 $2 0 2>&1 | cut -c1-200 | tail -12
done; echo "$(date +%H:%M) day chain 7 done"

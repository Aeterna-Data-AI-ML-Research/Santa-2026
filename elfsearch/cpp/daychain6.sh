#!/bin/bash
# daychain6.sh : Kaggle rounds 37-41 for 31 Dec - 1 Jan, after daychain5.sh (which pushes round 36 at about 06:00 on 31 Dec). Four notebooks per round (the account runs five batch
# sessions; one stays free for submissions). Each round's plan is written by scratchpad mkround.py when the round starts; its mode is read from scratchpad file roundmode
# (top2 = the 64 best-ranked records, fresh ones first, two standard runs each). Hours are counted from 27 Dec 00:00 (112 = 31 Dec 16:00, 132 = 1 Jan 12:00).
cd /Volumes/pics/kaggle/santa/elfsearch/cpp; S=/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad
while pgrep -f 'daychain5.sh' >/dev/null; do sleep 30; done
for r in "37 112" "38 117" "39 122" "40 127" "41 132"; do set -- $r
  WAIT=19000 PRE="python3 $S/mkround.py $1" ./nextr_c.sh $1 $2 0 2>&1 | cut -c1-200 | tail -12
done; echo "$(date +%H:%M) day chain 6 done"
